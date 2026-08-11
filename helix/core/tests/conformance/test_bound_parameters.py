"""A bound parameter must not be referenced twice in different type contexts.

PostgreSQL infers a parameter's type from where it appears. Use `:x` once in a
column position and again inside a `CASE`, a `COALESCE` or a comparison, and it
deduces two candidate types and refuses the whole statement:

    could not determine data type of parameter $7
    inconsistent types deduced for parameter $7

This has now cost twice. `:level` in the readiness query, and `:cref` in model
registration — where the effect was that **registering a model failed on every
path, for every provider**, and had never once worked. Neither failure was
caught by a unit test, because both statements are only reached by a route that
writes.

Two guards, because either alone is weak:

* a **static scan** that refuses the pattern, so the next occurrence fails at
  review rather than in somebody's browser;
* a **live smoke test** of the specific route that broke, because a scan only
  knows about patterns it was taught.

The fix is always one of: reference the parameter once, cast every occurrence
to the same type, or pass a second parameter. Casting one and not the other
turns *"could not determine"* into *"inconsistent types deduced"*, which looks
like progress and is not.
"""
from __future__ import annotations

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"


def _strip_sql_comments(sql: str) -> str:
    """Drop `--` comments before scanning.

    Necessary because the comments explaining THIS defect quote the offending
    parameter names — a scanner that reads its own documentation as evidence
    reports the fix as the bug.
    """
    return re.sub(r"--.*$", "", sql, flags=re.M)

#: The one shape that is genuinely fatal: `:x IS NULL` / `:x IS NOT NULL`.
#:
#: The rule has to be this narrow, and the first version was not. Most contexts
#: DO give PostgreSQL something to work with — `CASE WHEN :ok THEN` deduces
#: boolean, `COALESCE(:x, col)` deduces the column's type — so flagging every
#: repeated parameter in a CASE reported three working statements as defects.
#: A test that fails on correct code gets suppressed, and then it guards
#: nothing.
#:
#: A null test is different: it constrains the type to *nothing at all*. Pair it
#: with any other use of the same parameter and PostgreSQL has one candidate
#: type from one site and none from the other, which is exactly
#: "could not determine data type of parameter $N".
_NULL_TEST = re.compile(r":(\w+)\s+IS\s+(?:NOT\s+)?NULL", re.I)


def test_no_parameter_is_null_tested_and_also_bound_elsewhere():
    offenders: list[str] = []

    for path in sorted(APP.rglob("*.py")):
        src = path.read_text(encoding="utf-8")
        for block in re.finditer(r'"""(.*?)"""', src, re.S):
            sql = _strip_sql_comments(block.group(1))
            if ":" not in sql or not re.search(r"\b(INSERT|UPDATE|SELECT)\b", sql, re.I):
                continue

            for m in _NULL_TEST.finditer(sql):
                name = m.group(1)
                # An explicit cast at the null test resolves it.
                if re.search(rf"CAST\s*\(\s*:{name}\s+AS\b", sql, re.I):
                    continue
                if len(re.findall(rf":{name}\b", sql)) > 1:
                    offenders.append(
                        f"{path.relative_to(APP.parent)}: ':{name}' is null-tested AND bound "
                        f"elsewhere — {' '.join(sql.split())[:110]}"
                    )

    assert not offenders, (
        "A bound parameter is referenced in two type contexts. PostgreSQL will deduce two "
        "types and refuse the statement at execution — which no import check catches.\n"
        "Fix by referencing it once, or casting EVERY occurrence to the same type.\n  "
        + "\n  ".join(sorted(set(offenders)))
    )


def test_model_registration_statement_binds_cref_once():
    """The specific regression, named.

    `helix_model_registrations` takes both a `credential_ref` and a
    `credential_rotated_at` derived from whether that ref exists. Deriving the
    second from the first *inside the statement* is what broke it; a separate
    boolean keeps the timestamp on server time without the ambiguity.
    """
    src = (APP / "api" / "model_routes.py").read_text(encoding="utf-8")
    stmt = _strip_sql_comments(
        src[src.index("INSERT INTO helix_model_registrations") :][:1400]
    )

    assert stmt.count(":cref") == 1, (
        "':cref' is bound more than once in the registration INSERT. That is the exact "
        "shape that made model registration fail for every provider."
    )
    assert ":has_cred" in stmt, (
        "The rotation timestamp should be driven by a separate boolean, not by re-reading "
        "the credential parameter."
    )
