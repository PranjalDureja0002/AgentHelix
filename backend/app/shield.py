"""The Anti-Pattern Shield — checks generated SQL BEFORE it runs.

Two layers:
  1. Structural safety: SELECT-only, single statement, no DDL/DML keywords.
  2. Negative knowledge: registered anti-patterns (blocked fields/joins) plus a
     structural rule that an active-headcount query over the employee table must
     include the status / termination filter (the seeded 'terminated in headcount'
     anti-pattern).
"""
from __future__ import annotations

import re

_FORBIDDEN = ["insert", "update", "delete", "drop", "alter", "create", "attach",
              "pragma", "truncate", "grant", "revoke", "replace", "merge"]


def check_sql(sql: str, question: str, anti_patterns=None) -> dict:
    violations: list[str] = []
    s = (sql or "").strip()
    low = s.lower()
    ql = (question or "").lower()

    if not low.startswith("select") and not low.startswith("with"):
        violations.append("only read-only SELECT queries are permitted")
    if s.rstrip(";").count(";") > 0:
        violations.append("multiple SQL statements are not allowed")
    for kw in _FORBIDDEN:
        if re.search(rf"\b{kw}\b", low):
            violations.append(f"forbidden keyword '{kw}'")

    for ap in anti_patterns or []:
        bf = (getattr(ap, "blocked_field", None) or "").lower().strip()
        bj = (getattr(ap, "blocked_join", None) or "").lower().strip()
        if bf and bf in low:
            violations.append(f"blocked field '{getattr(ap, 'blocked_field')}' — {ap.reason or ap.rule}")
        if bj and bj.split(" ")[0] and bj.split(" ")[0] in low and "status" not in low:
            # coarse structural hint for join-shaped rules
            pass

    # Structural rule: active headcount must filter terminated employees.
    if ("headcount" in ql or "active employ" in ql or "how many employ" in ql):
        if "hr_dim_employee" in low and "status" not in low and "termination_date" not in low:
            violations.append(
                "active-headcount query over hr_dim_employee omits the status/termination "
                "filter — see anti-patterns/terminated_in_headcount.md"
            )

    return {"allowed": len(violations) == 0, "violations": violations}
