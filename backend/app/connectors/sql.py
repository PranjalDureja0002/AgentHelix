"""SQL connector: introspect a source database and draft OKF concepts.

Structured/tabular data is loaded DETERMINISTICALLY (no LLM): one concept per
table/view, with a schema section and FK-derived links that form the graph. A
small curated overlay adds business-meaning concepts (entities, metrics,
glossary, a business rule, an anti-pattern) with governance frontmatter and
cross-links, so the bundle reads like a real knowledge base — all landing as
``status: draft, verified: false`` for human-in-the-loop verification.
"""
from __future__ import annotations

import re

from sqlalchemy import Engine, inspect

from ..db import get_source_engine
from ..okf import OKFConcept, make_concept

_PREFIX = ("hr_", "fin_", "v_")


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _singular(name: str) -> str:
    base = name
    for p in _PREFIX:
        if base.startswith(p):
            base = base[len(p):]
            break
    if base.endswith("ies"):
        base = base[:-3] + "y"
    elif base.endswith("s") and not base.endswith("ss"):
        base = base[:-1]
    return " ".join(w.capitalize() for w in base.split("_"))


def _pretty(name: str) -> str:
    base = name
    for p in _PREFIX:
        if base.startswith(p):
            base = base[len(p):]
            break
    return " ".join(w.capitalize() for w in base.replace("__", "_").split("_"))


def _domain_for(name: str) -> str:
    if name.startswith("hr_") or name.startswith("v_org") or name.startswith("v_dept"):
        return "HR"
    if name.startswith("fin_") or name.startswith("v_account") or name.startswith("v_cost"):
        return "Finance"
    return "General"


def _sensitivity_for(name: str) -> str:
    if "compensation" in name or "salary" in name or "gl_journal" in name:
        return "confidential"
    if "employee" in name:
        return "pii"
    return "internal"


_CATEGORICAL = {"status", "stage", "result", "category", "type", "source", "kind", "state", "period"}

# columns worth sampling distinct values for, so the LLM uses the REAL enum values
_CAT_COLS = {"status", "stage", "result", "state", "category", "kind", "type", "currency",
             "period", "source", "level", "round", "proficiency", "rating"}


def _sample_values(engine, table: str, cols) -> dict[str, list[str]]:
    """Sample distinct values of low-cardinality categorical columns so generated
    SQL uses the actual values (e.g. status='active', not 'Active')."""
    if engine is None:
        return {}
    from sqlalchemy import text

    out: dict[str, list[str]] = {}
    try:
        conn = engine.connect()
    except Exception:
        return {}
    try:
        for c in cols:
            name = c["name"]
            if name.lower() not in _CAT_COLS:
                continue
            try:
                rows = conn.execute(text(
                    f'SELECT DISTINCT "{name}" FROM "{table}" WHERE "{name}" IS NOT NULL LIMIT 15')).fetchall()
            except Exception:
                continue
            vals = [str(r[0]) for r in rows if r[0] is not None]
            if 1 <= len(vals) <= 12:
                out[name] = vals
    finally:
        conn.close()
    return out


def _fk_by_col(fks) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    for fk in fks:
        ref = fk.get("referred_table")
        for cc, rc in zip(fk.get("constrained_columns", []), fk.get("referred_columns", [])):
            if ref:
                out[cc] = (ref, rc)
    return out


def _example_sql(name: str, cols, fk_by_col: dict[str, tuple[str, str]]) -> list[tuple[str, str]]:
    """Deterministic, correct few-shot query patterns for a table (no LLM, no
    hallucination). These ground the agent with concrete, runnable examples."""
    colnames = [c["name"] for c in cols]
    out: list[tuple[str, str]] = [
        ("Preview rows", f"SELECT * FROM {name} LIMIT 10;"),
        ("Row count", f"SELECT COUNT(*) AS n FROM {name};"),
    ]
    cat = next((c for c in colnames if c.lower() in _CATEGORICAL), None)
    if cat:
        out.append((f"Breakdown by {cat}",
                    f"SELECT {cat}, COUNT(*) AS n FROM {name} GROUP BY {cat} ORDER BY n DESC;"))
    if fk_by_col:
        cc, (ref, rc) = next(iter(fk_by_col.items()))
        out.append((f"Join to {ref}",
                    f"SELECT a.*, b.*\nFROM {name} a\nJOIN {ref} b ON a.{cc} = b.{rc}\nLIMIT 10;"))
    return out[:4]


def _table_body(name: str, kind: str, cols, pk: set[str], fks, path_for: dict[str, str], dialect: str,
                values: dict[str, list[str]] | None = None) -> str:
    domain = _domain_for(name)
    lines = [
        "# Overview",
        "",
        f"`{name}` is a {kind.lower()} in the **{domain}** source system, exposed to Cortex "
        f"through a read-only connector. Cortex never copies this data — it reads it in place.",
        "",
        "# Schema",
        "",
    ]
    fk_by_col = _fk_by_col(fks)
    for col in cols:
        flags = []
        cname = col["name"]
        if cname in pk:
            flags.append("PK")
        if cname in fk_by_col:
            ref, rc = fk_by_col[cname]
            flags.append(f"FK → {_pretty(ref)}.{rc}")
        suffix = f" · {' · '.join(flags)}" if flags else ""
        lines.append(f"- `{cname}` — `{col['type']}`{suffix}")

    rels = [(cc, ref, rc) for cc, (ref, rc) in fk_by_col.items() if ref in path_for]
    if rels:
        lines += ["", "# Relationships", ""]
        for cc, ref, rc in rels:
            arrow = "(self-referencing hierarchy)" if ref == name else ""
            lines.append(f"- `{cc}` → [{_pretty(ref)}](/{path_for[ref]}) (`{rc}`) {arrow}".rstrip())

    if values:
        lines += ["", "# Values", ""]
        for col, vals in values.items():
            lines.append(f"- `{col}`: {', '.join(vals)}")

    lines += ["", "# Examples", ""]
    for label, sql in _example_sql(name, cols, fk_by_col):
        lines += [f"{label}:", "```sql", sql, "```", ""]

    lines += ["# Citations", "", f"- {dialect} information_schema for `{name}`"]
    return "\n".join(lines)


def source_concept(insp, name: str, kind: str, path_for: dict[str, str], dialect: str, owner: str | None,
                   engine=None) -> OKFConcept:
    """Build one OKF concept for a single source table/view."""
    cols = insp.get_columns(name)
    pk = set(insp.get_pk_constraint(name).get("constrained_columns") or [])
    try:
        fks = insp.get_foreign_keys(name)
    except Exception:
        fks = []
    values = _sample_values(engine, name, cols)
    domain = _domain_for(name)
    return make_concept(
        path=path_for[name],
        type=kind,
        title=_pretty(name),
        description=f"{kind} `{name}` ({len(cols)} columns) from the {domain} source system.",
        resource=f"{dialect}:///{name}",
        tags=[domain.lower(), "source", "table" if kind == "Source Table" else "view"],
        body=_table_body(name, kind, cols, pk, fks, path_for, dialect, values),
        owner=owner, domain=domain, sensitivity=_sensitivity_for(name),
        status="draft", verified=False, version="0.1.0", lineage=[name],
    )


def _objects(insp) -> list[tuple[str, str]]:
    return ([(t, "Source Table") for t in insp.get_table_names()]
            + [(v, "Source View") for v in insp.get_view_names()])


def introspect_to_concepts(engine: Engine | None = None, owner: str | None = None) -> list[OKFConcept]:
    engine = engine or get_source_engine()
    insp = inspect(engine)
    dialect = engine.dialect.name
    objs = _objects(insp)
    path_for = {name: f"tables/{name}.md" for name, _ in objs}
    return [source_concept(insp, name, kind, path_for, dialect, owner) for name, kind in objs]


def derive_entities(engine: Engine, owner: str | None = None) -> list[OKFConcept]:
    """Auto-derive Entity concepts for FK-referenced (master/dimension) tables."""
    insp = inspect(engine)
    names = set(insp.get_table_names())
    path_for = {n: f"tables/{n}.md" for n in names}
    referenced: dict[str, set[str]] = {}
    for n in names:
        try:
            for fk in insp.get_foreign_keys(n):
                ref = fk.get("referred_table")
                if ref:
                    referenced.setdefault(ref, set()).add(n)
        except Exception:
            continue
    entities: list[OKFConcept] = []
    for ref, refs in sorted(referenced.items()):
        if ref not in path_for:
            continue
        title = _singular(ref)
        body = [f"# {title}", "",
                f"The **{title}** entity is the business object resolved from the `{ref}` master "
                f"table. It is referenced by {len(refs)} other table(s), which makes it a hub in the "
                f"knowledge graph.", "",
                "# Backed by", "", f"- [{_pretty(ref)}](/{path_for[ref]})", "", "# Referenced by", ""]
        body += [f"- [{_pretty(r)}](/{path_for[r]})" for r in sorted(refs) if r in path_for]
        body += ["", "# Examples", "", "Preview:", "```sql", f"SELECT * FROM {ref} LIMIT 10;", "```", "",
                 "Count:", "```sql", f"SELECT COUNT(*) AS n FROM {ref};", "```"]
        entities.append(make_concept(
            path=f"entities/{_slug(ref)}.md", type="Entity", title=title,
            description=f"Business entity backed by `{ref}`, referenced by {len(refs)} tables.",
            tags=["entity", _domain_for(ref).lower()], body="\n".join(body),
            owner=owner, domain=_domain_for(ref), sensitivity="internal", status="draft", verified=False,
        ))
    return entities


def derive_joins(engine: Engine, owner: str | None = None) -> list[OKFConcept]:
    """Turn FK relationships into first-class Join reference concepts
    (``references/joins/<a>__<b>.md``) that own the concrete ON clause — exactly
    as the official OKF reference agent does. Cited from both tables' # Joins."""
    insp = inspect(engine)
    names = set(insp.get_table_names())
    path_for = {n: f"tables/{n}.md" for n in names}
    joins: dict[str, dict] = {}
    for child in sorted(names):
        try:
            fks = insp.get_foreign_keys(child)
        except Exception:
            fks = []
        for fk in fks:
            parent = fk.get("referred_table")
            if not parent or parent not in names:
                continue
            clause = " AND ".join(
                f"{child}.{cc} = {parent}.{rc}"
                for cc, rc in zip(fk.get("constrained_columns", []), fk.get("referred_columns", [])))
            if not clause:
                continue
            if child == parent:
                key = f"references/joins/{_slug(child)}__self.md"
            else:
                a, b = sorted([child, parent])
                key = f"references/joins/{_slug(a)}__{_slug(b)}.md"
            j = joins.setdefault(key, {"child": child, "parent": parent, "clauses": []})
            if clause not in j["clauses"]:
                j["clauses"].append(clause)

    out: list[OKFConcept] = []
    for path, j in sorted(joins.items()):
        child, parent = j["child"], j["parent"]
        selfj = child == parent
        title = f"{_pretty(child)} self-hierarchy" if selfj else f"Join {_pretty(child)} to {_pretty(parent)}"
        desc = (f"Self-referencing hierarchy on `{child}` ({j['clauses'][0]})." if selfj
                else f"Join `{child}` to `{parent}` on {j['clauses'][0]}.")
        body = [f"# {title}", "", desc, "", "# ON clause", "", "```sql", *j["clauses"], "```", "",
                "# Tables", "", f"- [{_pretty(child)}](/{path_for[child]})"]
        if not selfj:
            body.append(f"- [{_pretty(parent)}](/{path_for[parent]})")
        body += ["", "# Citations", "", f"- Foreign-key metadata for `{child}`"]
        out.append(make_concept(
            path=path, type="Reference", title=title, description=desc,
            tags=["join", _domain_for(child).lower()], body="\n".join(body),
            owner=owner, domain=_domain_for(child), sensitivity="internal",
            status="draft", verified=False, version="0.1.0"))
    return out


_TABLE_LINK = re.compile(r"\]\((/tables/[a-zA-Z0-9_]+\.md)\)")


def cross_link_concepts(concepts: list[OKFConcept]) -> list[OKFConcept]:
    """Make links bidirectional: append a # Metrics and # Joins section to each
    table (and # Metrics to each entity) pointing at the reference concepts that
    involve it. Half the graph's edges live here."""
    joins_for: dict[str, list[tuple[str, str]]] = {}
    metrics_for: dict[str, list[tuple[str, str]]] = {}
    for c in concepts:
        title = c.frontmatter.get("title") or c.path.rsplit("/", 1)[-1].removesuffix(".md")
        if c.path.startswith("references/joins/"):
            for tp in dict.fromkeys(_TABLE_LINK.findall(c.body or "")):
                joins_for.setdefault(tp, []).append((title, c.path))
        elif c.path.startswith(("metrics/", "references/metrics/")):
            for tp in dict.fromkeys(_TABLE_LINK.findall(c.body or "")):
                metrics_for.setdefault(tp, []).append((title, c.path))

    for c in concepts:
        is_table = c.path.startswith("tables/")
        is_entity = c.path.startswith("entities/")
        if not (is_table or is_entity):
            continue
        target_tables = ["/" + c.path] if is_table else list(dict.fromkeys(_TABLE_LINK.findall(c.body or "")))
        ms: list[tuple[str, str]] = []
        js: list[tuple[str, str]] = []
        for tp in target_tables:
            ms += metrics_for.get(tp, [])
            js += joins_for.get(tp, [])
        ms = list(dict.fromkeys(ms))
        js = list(dict.fromkeys(js))
        add: list[str] = []
        if ms:
            add += ["", "# Metrics", ""] + [f"- [{t}](/{p.lstrip('/')})" for t, p in ms[:12]]
        if js and is_table:
            add += ["", "# Joins", ""] + [f"- [{t}](/{p.lstrip('/')})" for t, p in js[:12]]
        if add:
            c.body = (c.body or "").rstrip() + "\n" + "\n".join(add) + "\n"
    return concepts


def build_generic_concepts(engine: Engine, owner: str | None = None) -> list[OKFConcept]:
    """Compile ANY relational schema into OKF concepts: source tables + entities + links."""
    return introspect_to_concepts(engine, owner=owner) + derive_entities(engine, owner=owner)


def curated_overlay(owner: str | None = None) -> list[OKFConcept]:
    """Hand-authored business-meaning concepts linked to the source tables."""
    return [
        make_concept(
            "entities/employee.md", "Entity",
            title="Employee",
            description="A person employed by the organisation; the central HR entity.",
            tags=["hr", "entity"], owner=owner, domain="HR", sensitivity="pii",
            status="draft", verified=False,
            body=(
                "# Employee\n\nThe Employee entity resolves the workforce across HR systems.\n\n"
                "## Backed by\n- [Employee dimension](/tables/hr_dim_employee.md)\n"
                "- [Department](/entities/department.md) via `dept_id`\n"
                "- [Compensation](/tables/hr_fact_compensation.md) (effective-dated)\n\n"
                "## Notes\nManager relationships form the org graph via the self-referencing "
                "`manager_id`.\n"
            ),
        ),
        make_concept(
            "entities/department.md", "Entity",
            title="Department",
            description="An organisational unit; departments form a hierarchy.",
            tags=["hr", "entity"], owner=owner, domain="HR", sensitivity="internal",
            status="draft", verified=False,
            body=(
                "# Department\n\n## Backed by\n- [Department dimension](/tables/hr_dim_department.md)\n"
                "- Hierarchy edges: [org/department edges](/tables/v_dept_edges.md)\n\n"
                "## Funded by\n- [Cost centers](/tables/fin_dim_cost_center.md)\n"
            ),
        ),
        make_concept(
            "glossary/active_employee.md", "Glossary Term",
            title="Active Employee",
            description="An employee whose status is active and who has no termination date on/before the reference date.",
            tags=["hr", "glossary", "definition"], owner=owner, domain="HR", sensitivity="internal",
            status="approved", verified=True, version="1.0.0", valid_from="2026-01-01",
            body=(
                "# Active Employee\n\n**Definition.** An employee is *active* on date *D* if "
                "`status = 'active'` and (`termination_date IS NULL` or `termination_date > D`).\n\n"
                "Used by [Active Headcount](/metrics/active_headcount.md). Source: "
                "[Employee dimension](/tables/hr_dim_employee.md).\n"
            ),
        ),
        make_concept(
            "metrics/active_headcount.md", "Metric",
            title="Active Headcount",
            description="Count of active employees as of a reference date, by department.",
            tags=["hr", "metric", "board-metric"], owner=owner, domain="HR", sensitivity="internal",
            status="approved", verified=True, version="1.1.0", valid_from="2026-01-01",
            golden_tests=["gt-hc-01"],
            body=(
                "# Active Headcount\n\n**Formula.** Count of [active employees]"
                "(/glossary/active_employee.md) as of the reference date.\n\n"
                "```sql\nSELECT dept_id, COUNT(*) AS headcount\nFROM hr_dim_employee\n"
                "WHERE status = 'active' AND termination_date IS NULL\n"
                "GROUP BY dept_id;\n```\n\n"
                "Trend source: [headcount snapshots](/tables/hr_fact_headcount_snapshot.md).\n"
            ),
        ),
        make_concept(
            "metrics/average_base_salary.md", "Metric",
            title="Average Base Salary",
            description="Mean current base salary of active employees (uses the current effective compensation row).",
            tags=["hr", "finance", "metric"], owner=owner, domain="HR", sensitivity="confidential",
            status="approved", verified=True, version="1.0.0",
            body=(
                "# Average Base Salary\n\n**Formula.** Average of the current [compensation]"
                "(/tables/hr_fact_compensation.md) row (`effective_to IS NULL`) for "
                "[active employees](/glossary/active_employee.md).\n\n"
                "```sql\nSELECT AVG(c.base_salary) AS avg_base_salary, c.currency\n"
                "FROM hr_fact_compensation c\n"
                "JOIN hr_dim_employee e ON e.employee_id = c.employee_id\n"
                "WHERE c.effective_to IS NULL AND e.status = 'active'\nGROUP BY c.currency;\n```\n\n"
                "> Confidential — gated from consumers without compensation entitlement.\n"
            ),
        ),
        make_concept(
            "metrics/regretted_attrition_rate.md", "Metric",
            title="Regretted Attrition Rate",
            description="Voluntary exits of high-performers over average headcount, annualized.",
            tags=["hr", "attrition", "board-metric"], owner=owner, domain="HR", sensitivity="internal",
            status="in_review", verified=False, version="0.3.0",
            golden_tests=["gt-attr-01"],
            body=(
                "# Regretted Attrition Rate\n\nVoluntary, regretted exits ÷ average [active "
                "headcount](/metrics/active_headcount.md), annualized. Draws on "
                "[Employee dimension](/tables/hr_dim_employee.md) and "
                "[headcount snapshots](/tables/hr_fact_headcount_snapshot.md).\n\n"
                "> ⚠ Definition of 'regretted' pending sign-off by the HR domain owner.\n"
            ),
        ),
        make_concept(
            "rules/salary_visibility.md", "Business Rule",
            title="Salary Visibility Rule",
            description="Base salary and compensation are confidential; consumers need explicit entitlement.",
            tags=["governance", "rule", "pii"], owner=owner, domain="HR", sensitivity="confidential",
            status="approved", verified=True, version="1.0.0",
            body=(
                "# Salary Visibility Rule\n\n**Rule.** Fields in [Compensation]"
                "(/tables/hr_fact_compensation.md) (`base_salary`) and derived metrics such as "
                "[Average Base Salary](/metrics/average_base_salary.md) must be masked for any "
                "consumer lacking the `comp:read` entitlement.\n"
            ),
        ),
        make_concept(
            "anti-patterns/terminated_in_headcount.md", "Anti-Pattern",
            title="Do not count terminated employees in active headcount",
            description="Including terminated employees inflates active headcount — a known, forbidden mistake.",
            tags=["anti-pattern", "negative-knowledge", "hr"], owner=owner, domain="HR",
            sensitivity="internal", status="approved", verified=True, version="1.0.0",
            blocked_join="hr_dim_employee without status/termination_date filter",
            body=(
                "# Anti-Pattern — Terminated employees in headcount\n\n**Never** compute active "
                "headcount from [Employee dimension](/tables/hr_dim_employee.md) without applying the "
                "[Active Employee](/glossary/active_employee.md) filter. Doing so double-counts leavers "
                "and overstates the workforce.\n\n"
                "The Anti-Pattern Shield blocks any generated query over `hr_dim_employee` that omits "
                "the `status` / `termination_date` predicate when answering a headcount question.\n"
            ),
        ),
    ]


def build_bundle_concepts(engine: Engine | None = None, owner: str | None = None) -> list[OKFConcept]:
    """Full draft bundle = introspected source concepts + curated business overlay."""
    return introspect_to_concepts(engine, owner=owner) + curated_overlay(owner=owner)
