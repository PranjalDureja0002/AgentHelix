"""Seed a DB-agnostic HR-primary + light-Finance SOURCE database.

Runs against ``SOURCE_DATABASE_URL`` (SQLite by default). Table names are
prefixed ``hr_`` / ``fin_`` instead of using Postgres schemas so the exact same
DDL works on SQLite and Postgres. Deterministic (fixed random seed) so the
knowledge graph is reproducible.

Run directly:  python -m app.seed.seed_hr_finance
"""
from __future__ import annotations

import random
from datetime import date, timedelta

from faker import Faker
from sqlalchemy import (
    Column,
    Date,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    insert,
    text,
)
from sqlalchemy.engine import Engine

from ..config import get_settings

md = MetaData()

# --------------------------------------------------------------------------- #
#  Schema (HR)
# --------------------------------------------------------------------------- #
hr_department = Table(
    "hr_dim_department", md,
    Column("dept_id", Integer, primary_key=True),
    Column("dept_name", String(120)),
    Column("parent_dept_id", Integer, ForeignKey("hr_dim_department.dept_id")),
    Column("cost_center_code", String(40)),
)
hr_job = Table(
    "hr_dim_job", md,
    Column("job_id", Integer, primary_key=True),
    Column("job_title", String(120)),
    Column("job_family", String(80)),
    Column("level", Integer),
)
hr_employee = Table(
    "hr_dim_employee", md,
    Column("employee_id", Integer, primary_key=True),
    Column("full_name", String(160)),
    Column("email", String(200)),
    Column("dept_id", Integer, ForeignKey("hr_dim_department.dept_id")),
    Column("job_id", Integer, ForeignKey("hr_dim_job.job_id")),
    Column("manager_id", Integer, ForeignKey("hr_dim_employee.employee_id")),
    Column("location", String(80)),
    Column("hire_date", Date),
    Column("termination_date", Date),
    Column("status", String(20)),
)
hr_comp = Table(
    "hr_fact_compensation", md,
    Column("comp_id", Integer, primary_key=True),
    Column("employee_id", Integer, ForeignKey("hr_dim_employee.employee_id")),
    Column("base_salary", Float),
    Column("currency", String(8)),
    Column("effective_from", Date),
    Column("effective_to", Date),
)
hr_headcount = Table(
    "hr_fact_headcount_snapshot", md,
    Column("snapshot_id", Integer, primary_key=True),
    Column("snapshot_date", Date),
    Column("dept_id", Integer, ForeignKey("hr_dim_department.dept_id")),
    Column("headcount", Integer),
)
hr_leave = Table(
    "hr_fact_leave", md,
    Column("leave_id", Integer, primary_key=True),
    Column("employee_id", Integer, ForeignKey("hr_dim_employee.employee_id")),
    Column("leave_type", String(40)),
    Column("start_date", Date),
    Column("end_date", Date),
    Column("status", String(20)),
)

# --------------------------------------------------------------------------- #
#  Schema (Finance — light)
# --------------------------------------------------------------------------- #
fin_account = Table(
    "fin_dim_account", md,
    Column("account_id", Integer, primary_key=True),
    Column("account_code", String(20)),
    Column("account_name", String(160)),
    Column("account_type", String(40)),
    Column("parent_account_id", Integer, ForeignKey("fin_dim_account.account_id")),
)
fin_cost_center = Table(
    "fin_dim_cost_center", md,
    Column("cost_center_id", Integer, primary_key=True),
    Column("name", String(120)),
    Column("dept_id", Integer, ForeignKey("hr_dim_department.dept_id")),
)
fin_vendor = Table(
    "fin_dim_vendor", md,
    Column("vendor_id", Integer, primary_key=True),
    Column("vendor_name", String(160)),
    Column("category", String(80)),
    Column("status", String(20)),
)
fin_gl = Table(
    "fin_fact_gl_journal", md,
    Column("journal_id", Integer, primary_key=True),
    Column("posting_date", Date),
    Column("account_id", Integer, ForeignKey("fin_dim_account.account_id")),
    Column("cost_center_id", Integer, ForeignKey("fin_dim_cost_center.cost_center_id")),
    Column("debit", Float),
    Column("credit", Float),
    Column("currency", String(8)),
    Column("approval_status", String(20)),
    Column("approved_by", String(120)),
)
fin_ap = Table(
    "fin_fact_ap_invoice", md,
    Column("invoice_id", Integer, primary_key=True),
    Column("vendor_id", Integer, ForeignKey("fin_dim_vendor.vendor_id")),
    Column("cost_center_id", Integer, ForeignKey("fin_dim_cost_center.cost_center_id")),
    Column("invoice_date", Date),
    Column("due_date", Date),
    Column("amount", Float),
    Column("status", String(20)),
)
fin_budget = Table(
    "fin_fact_budget_vs_actual", md,
    Column("row_id", Integer, primary_key=True),
    Column("period", String(10)),
    Column("cost_center_id", Integer, ForeignKey("fin_dim_cost_center.cost_center_id")),
    Column("account_id", Integer, ForeignKey("fin_dim_account.account_id")),
    Column("budget_amount", Float),
    Column("actual_amount", Float),
)

# Pre-projected node/edge feeds — the connector loads the graph deterministically
# from these, with no LLM extraction.
VIEWS: dict[str, str] = {
    "v_org_edges": (
        "SELECT employee_id AS source_employee_id, manager_id AS target_employee_id, "
        "'reports_to' AS edge_type FROM hr_dim_employee WHERE manager_id IS NOT NULL"
    ),
    "v_dept_edges": (
        "SELECT dept_id AS child_dept_id, parent_dept_id, 'part_of' AS edge_type "
        "FROM hr_dim_department WHERE parent_dept_id IS NOT NULL"
    ),
    "v_account_edges": (
        "SELECT account_id AS child_account_id, parent_account_id, 'rolls_up_to' AS edge_type "
        "FROM fin_dim_account WHERE parent_account_id IS NOT NULL"
    ),
    "v_costcenter_dept_edges": (
        "SELECT cost_center_id, dept_id, 'funds' AS edge_type "
        "FROM fin_dim_cost_center WHERE dept_id IS NOT NULL"
    ),
}

LOCATIONS = ["Bengaluru", "Mumbai", "Pune", "Gurugram", "Hyderabad", "Chennai"]
LEAVE_TYPES = ["Annual", "Sick", "Casual", "Maternity", "Unpaid"]


def _months_back(n: int, base: date) -> date:
    y, m = base.year, base.month - n
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, 1)


def seed_all(engine: Engine | None = None) -> dict:
    settings = get_settings()
    engine = engine or create_engine(
        settings.source_database_url,
        connect_args={"check_same_thread": False} if settings.source_database_url.startswith("sqlite") else {},
        future=True,
    )

    Faker.seed(42)
    random.seed(42)
    fake = Faker("en_IN")
    today = date(2026, 6, 30)

    # ---- reset ----
    with engine.begin() as conn:
        for vname in VIEWS:
            conn.execute(text(f"DROP VIEW IF EXISTS {vname}"))
    md.drop_all(engine)
    md.create_all(engine)

    # ---- departments (a real tree) ----
    departments = [
        (1, "Executive Office", None, "CC-1000"),
        (2, "Human Resources", 1, "CC-2000"),
        (3, "Finance", 1, "CC-3000"),
        (4, "Engineering", 1, "CC-4000"),
        (5, "Sales", 1, "CC-5000"),
        (6, "Operations", 1, "CC-6000"),
        (7, "Talent Acquisition", 2, "CC-2100"),
        (8, "HR Operations", 2, "CC-2200"),
        (9, "Financial Planning & Analysis", 3, "CC-3100"),
        (10, "Controllership", 3, "CC-3200"),
        (11, "Platform Engineering", 4, "CC-4100"),
        (12, "Data Engineering", 4, "CC-4200"),
        (13, "Field Sales", 5, "CC-5100"),
        (14, "Inside Sales", 5, "CC-5200"),
        (15, "Facilities", 6, "CC-6100"),
    ]
    leaf_depts = [7, 8, 9, 10, 11, 12, 13, 14, 15]

    jobs = [
        (1, "Chief Executive Officer", "Executive", 9),
        (2, "Vice President", "Leadership", 8),
        (3, "Senior Manager", "Management", 7),
        (4, "Manager", "Management", 6),
        (5, "Lead Specialist", "Individual Contributor", 5),
        (6, "Senior Specialist", "Individual Contributor", 4),
        (7, "Specialist", "Individual Contributor", 3),
        (8, "Associate", "Individual Contributor", 2),
    ]
    salary_by_level = {9: 9_500_000, 8: 6_200_000, 7: 3_400_000, 6: 2_450_000,
                       5: 1_850_000, 4: 1_350_000, 3: 950_000, 2: 680_000}

    employees: list[dict] = []
    next_emp = 1

    # CEO
    ceo_id = next_emp
    employees.append(dict(
        employee_id=ceo_id, full_name=fake.name(), email=None, dept_id=1, job_id=1,
        manager_id=None, location="Bengaluru",
        hire_date=date(2015, 4, 1), termination_date=None, status="active",
    ))
    next_emp += 1

    # VPs for each top-level dept (2..6) reporting to CEO
    vp_of_top: dict[int, int] = {}
    for dept_id in (2, 3, 4, 5, 6):
        vid = next_emp
        employees.append(dict(
            employee_id=vid, full_name=fake.name(), email=None, dept_id=dept_id, job_id=2,
            manager_id=ceo_id, location=random.choice(LOCATIONS),
            hire_date=fake.date_between(date(2016, 1, 1), date(2019, 12, 31)),
            termination_date=None, status="active",
        ))
        vp_of_top[dept_id] = vid
        next_emp += 1

    # Manager per leaf dept reporting to its parent's VP
    mgr_of_leaf: dict[int, int] = {}
    parent_of = {d[0]: d[2] for d in departments}
    for dept_id in leaf_depts:
        mid = next_emp
        top_parent = parent_of[dept_id]
        employees.append(dict(
            employee_id=mid, full_name=fake.name(), email=None, dept_id=dept_id, job_id=3,
            manager_id=vp_of_top.get(top_parent, ceo_id), location=random.choice(LOCATIONS),
            hire_date=fake.date_between(date(2017, 1, 1), date(2021, 12, 31)),
            termination_date=None, status="active",
        ))
        mgr_of_leaf[dept_id] = mid
        next_emp += 1

    # Individual contributors across leaf depts
    IC_TOTAL = 105
    for _ in range(IC_TOTAL):
        dept_id = random.choice(leaf_depts)
        job_id = random.choice([5, 6, 7, 7, 8, 8])
        hire = fake.date_between(date(2019, 1, 1), date(2026, 3, 1))
        terminated = random.random() < 0.08
        term_date = fake.date_between(hire, today) if terminated else None
        employees.append(dict(
            employee_id=next_emp, full_name=fake.name(), email=None, dept_id=dept_id, job_id=job_id,
            manager_id=mgr_of_leaf[dept_id], location=random.choice(LOCATIONS),
            hire_date=hire, termination_date=term_date,
            status="terminated" if terminated else "active",
        ))
        next_emp += 1

    # emails from names (deterministic, unique)
    used = set()
    for e in employees:
        base = e["full_name"].lower().replace(" ", ".").replace("'", "")
        email = f"{base}@client.example"
        i = 2
        while email in used:
            email = f"{base}{i}@client.example"
            i += 1
        used.add(email)
        e["email"] = email

    # ---- compensation (effective-dated / bi-temporal) ----
    comps: list[dict] = []
    cid = 1
    for e in employees:
        lvl = next(j[3] for j in jobs if j[0] == e["job_id"])
        base_now = int(salary_by_level[lvl] * random.uniform(0.9, 1.15))
        # a prior band that was superseded (records history rather than overwriting)
        raise_date = _months_back(random.choice([8, 12, 14]), today)
        if e["hire_date"] < raise_date:
            comps.append(dict(comp_id=cid, employee_id=e["employee_id"],
                              base_salary=round(base_now * random.uniform(0.82, 0.94), -3),
                              currency="INR", effective_from=e["hire_date"],
                              effective_to=raise_date - timedelta(days=1)))
            cid += 1
            comps.append(dict(comp_id=cid, employee_id=e["employee_id"], base_salary=float(base_now),
                              currency="INR", effective_from=raise_date, effective_to=None))
            cid += 1
        else:
            comps.append(dict(comp_id=cid, employee_id=e["employee_id"], base_salary=float(base_now),
                              currency="INR", effective_from=e["hire_date"], effective_to=None))
            cid += 1

    # ---- headcount snapshots (24 months x leaf depts) ----
    snaps: list[dict] = []
    sid = 1
    for n in range(24):
        snap_date = _months_back(n, today)
        for dept_id in leaf_depts:
            hc = sum(1 for e in employees
                     if e["dept_id"] == dept_id and e["hire_date"] <= snap_date
                     and (e["termination_date"] is None or e["termination_date"] > snap_date))
            snaps.append(dict(snapshot_id=sid, snapshot_date=snap_date, dept_id=dept_id, headcount=hc))
            sid += 1

    # ---- leave ----
    leaves: list[dict] = []
    lid = 1
    for _ in range(80):
        e = random.choice(employees)
        start = fake.date_between(date(2025, 1, 1), today)
        leaves.append(dict(leave_id=lid, employee_id=e["employee_id"],
                           leave_type=random.choice(LEAVE_TYPES), start_date=start,
                           end_date=start + timedelta(days=random.randint(1, 12)),
                           status=random.choice(["approved", "approved", "pending", "rejected"])))
        lid += 1

    # ---- finance: chart of accounts (hierarchy) ----
    accounts = [
        (1, "1000", "Assets", "Asset", None),
        (2, "2000", "Liabilities", "Liability", None),
        (3, "3000", "Equity", "Equity", None),
        (4, "4000", "Revenue", "Revenue", None),
        (5, "5000", "Operating Expenses", "Expense", None),
        (6, "5100", "Salaries & Wages", "Expense", 5),
        (7, "5200", "Travel & Entertainment", "Expense", 5),
        (8, "5300", "Facilities & Rent", "Expense", 5),
        (9, "5400", "Software & Subscriptions", "Expense", 5),
        (10, "5500", "Professional Services", "Expense", 5),
        (11, "4100", "Product Revenue", "Revenue", 4),
        (12, "4200", "Services Revenue", "Revenue", 4),
        (13, "1100", "Cash & Equivalents", "Asset", 1),
        (14, "1200", "Accounts Receivable", "Asset", 1),
        (15, "2100", "Accounts Payable", "Liability", 2),
    ]
    expense_accounts = [6, 7, 8, 9, 10]

    cost_centers = [
        (i + 1, dep[1] + " Cost Center", dep[0])
        for i, dep in enumerate(departments) if dep[0] in leaf_depts + [1]
    ]
    cc_ids = [c[0] for c in cost_centers]

    vendors = [(i + 1, fake.company(),
                random.choice(["IT", "Facilities", "Travel", "Consulting", "Logistics"]),
                random.choice(["active", "active", "on_hold"])) for i in range(15)]
    vendor_ids = [v[0] for v in vendors]

    approvers = [fake.name() for _ in range(4)]
    gl_rows: list[dict] = []
    for jid in range(1, 601):
        posting = _months_back(random.randint(0, 23), today) + timedelta(days=random.randint(0, 27))
        amt = round(random.uniform(5_000, 900_000), 2)
        debit_side = random.random() < 0.7
        status = random.choices(["approved", "pending", "rejected"], weights=[80, 15, 5])[0]
        gl_rows.append(dict(
            journal_id=jid, posting_date=posting,
            account_id=random.choice(expense_accounts + [11, 12, 14]),
            cost_center_id=random.choice(cc_ids),
            debit=amt if debit_side else 0.0, credit=0.0 if debit_side else amt,
            currency="INR", approval_status=status,
            approved_by=random.choice(approvers) if status == "approved" else None,
        ))

    ap_rows: list[dict] = []
    for iid in range(1, 121):
        inv = _months_back(random.randint(0, 11), today) + timedelta(days=random.randint(0, 27))
        ap_rows.append(dict(
            invoice_id=iid, vendor_id=random.choice(vendor_ids), cost_center_id=random.choice(cc_ids),
            invoice_date=inv, due_date=inv + timedelta(days=random.choice([30, 45, 60])),
            amount=round(random.uniform(10_000, 750_000), 2),
            status=random.choices(["paid", "open", "overdue"], weights=[60, 30, 10])[0],
        ))

    budget_rows: list[dict] = []
    rid = 1
    for n in range(12):
        period = _months_back(n, today).strftime("%Y-%m")
        for cc in cc_ids:
            for acct in expense_accounts:
                budget = round(random.uniform(200_000, 2_000_000), -3)
                budget_rows.append(dict(
                    row_id=rid, period=period, cost_center_id=cc, account_id=acct,
                    budget_amount=budget, actual_amount=round(budget * random.uniform(0.7, 1.25), -3),
                ))
                rid += 1

    # ---- insert everything ----
    with engine.begin() as conn:
        conn.execute(insert(hr_department), [
            dict(dept_id=d[0], dept_name=d[1], parent_dept_id=d[2], cost_center_code=d[3]) for d in departments])
        conn.execute(insert(hr_job), [
            dict(job_id=j[0], job_title=j[1], job_family=j[2], level=j[3]) for j in jobs])
        conn.execute(insert(hr_employee), employees)
        conn.execute(insert(hr_comp), comps)
        conn.execute(insert(hr_headcount), snaps)
        conn.execute(insert(hr_leave), leaves)
        conn.execute(insert(fin_account), [
            dict(account_id=a[0], account_code=a[1], account_name=a[2], account_type=a[3], parent_account_id=a[4])
            for a in accounts])
        conn.execute(insert(fin_cost_center), [
            dict(cost_center_id=c[0], name=c[1], dept_id=c[2]) for c in cost_centers])
        conn.execute(insert(fin_vendor), [
            dict(vendor_id=v[0], vendor_name=v[1], category=v[2], status=v[3]) for v in vendors])
        conn.execute(insert(fin_gl), gl_rows)
        conn.execute(insert(fin_ap), ap_rows)
        conn.execute(insert(fin_budget), budget_rows)
        for vname, vsql in VIEWS.items():
            conn.execute(text(f"CREATE VIEW {vname} AS {vsql}"))

    summary = {
        "database_url": settings.source_database_url,
        "departments": len(departments),
        "jobs": len(jobs),
        "employees": len(employees),
        "compensation_rows": len(comps),
        "headcount_snapshots": len(snaps),
        "leave_rows": len(leaves),
        "accounts": len(accounts),
        "cost_centers": len(cost_centers),
        "vendors": len(vendors),
        "gl_journal_rows": len(gl_rows),
        "ap_invoices": len(ap_rows),
        "budget_rows": len(budget_rows),
        "views": list(VIEWS),
    }
    return summary


if __name__ == "__main__":
    import json

    print(json.dumps(seed_all(), indent=2, default=str))
