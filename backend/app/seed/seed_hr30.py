"""Generate a realistic ~30-table HR schema into ANY SQLAlchemy engine
(PostgreSQL or SQLite). Deterministic (fixed seed). Nothing hardcoded — all
rows are generated with Faker and wired with real foreign keys.

Run standalone against the default source, or call seed(engine) with a live
Postgres connection from a configured DataSource.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

from faker import Faker
from sqlalchemy import (
    Boolean, Column, Date, Float, ForeignKey, Integer, MetaData, String, Table, create_engine, insert,
)
from sqlalchemy.engine import Engine

md = MetaData()


def _t(name, *cols):
    return Table(name, md, *cols)


# ---- dimensions ----
hr_location = _t("hr_location", Column("location_id", Integer, primary_key=True),
                 Column("name", String(120)), Column("city", String(80)), Column("country", String(80)))
hr_org_unit = _t("hr_org_unit", Column("org_unit_id", Integer, primary_key=True), Column("name", String(120)),
                 Column("parent_org_unit_id", Integer, ForeignKey("hr_org_unit.org_unit_id")))
hr_department = _t("hr_department", Column("department_id", Integer, primary_key=True), Column("name", String(120)),
                   Column("org_unit_id", Integer, ForeignKey("hr_org_unit.org_unit_id")),
                   Column("parent_department_id", Integer, ForeignKey("hr_department.department_id")))
hr_cost_center = _t("hr_cost_center", Column("cost_center_id", Integer, primary_key=True), Column("code", String(40)),
                    Column("name", String(120)), Column("department_id", Integer, ForeignKey("hr_department.department_id")))
hr_job_family = _t("hr_job_family", Column("job_family_id", Integer, primary_key=True), Column("name", String(120)))
hr_job = _t("hr_job", Column("job_id", Integer, primary_key=True), Column("title", String(120)),
            Column("job_family_id", Integer, ForeignKey("hr_job_family.job_family_id")), Column("level", Integer))
hr_pay_grade = _t("hr_pay_grade", Column("pay_grade_id", Integer, primary_key=True), Column("code", String(20)),
                  Column("min_salary", Float), Column("max_salary", Float))
hr_salary_band = _t("hr_salary_band", Column("band_id", Integer, primary_key=True),
                    Column("pay_grade_id", Integer, ForeignKey("hr_pay_grade.pay_grade_id")),
                    Column("currency", String(8)), Column("midpoint", Float))
hr_position = _t("hr_position", Column("position_id", Integer, primary_key=True), Column("title", String(120)),
                 Column("job_id", Integer, ForeignKey("hr_job.job_id")),
                 Column("department_id", Integer, ForeignKey("hr_department.department_id")),
                 Column("is_open", Boolean))
hr_benefit_plan = _t("hr_benefit_plan", Column("benefit_plan_id", Integer, primary_key=True),
                     Column("name", String(120)), Column("category", String(60)), Column("monthly_cost", Float))
hr_leave_type = _t("hr_leave_type", Column("leave_type_id", Integer, primary_key=True),
                   Column("name", String(60)), Column("annual_quota", Integer))
hr_skill = _t("hr_skill", Column("skill_id", Integer, primary_key=True), Column("name", String(80)), Column("category", String(60)))
hr_competency = _t("hr_competency", Column("competency_id", Integer, primary_key=True), Column("name", String(80)))
hr_training_course = _t("hr_training_course", Column("course_id", Integer, primary_key=True),
                        Column("title", String(160)), Column("provider", String(120)), Column("hours", Integer))

# ---- core ----
hr_employee = _t("hr_employee", Column("employee_id", Integer, primary_key=True), Column("full_name", String(160)),
                 Column("email", String(200)), Column("department_id", Integer, ForeignKey("hr_department.department_id")),
                 Column("job_id", Integer, ForeignKey("hr_job.job_id")),
                 Column("position_id", Integer, ForeignKey("hr_position.position_id")),
                 Column("manager_id", Integer, ForeignKey("hr_employee.employee_id")),
                 Column("location_id", Integer, ForeignKey("hr_location.location_id")),
                 Column("pay_grade_id", Integer, ForeignKey("hr_pay_grade.pay_grade_id")),
                 Column("hire_date", Date), Column("termination_date", Date), Column("status", String(20)))

# ---- facts / bridges ----
hr_employment_history = _t("hr_employment_history", Column("history_id", Integer, primary_key=True),
                           Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                           Column("job_id", Integer, ForeignKey("hr_job.job_id")),
                           Column("department_id", Integer, ForeignKey("hr_department.department_id")),
                           Column("effective_from", Date), Column("effective_to", Date))
hr_compensation = _t("hr_compensation", Column("comp_id", Integer, primary_key=True),
                     Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                     Column("base_salary", Float), Column("currency", String(8)),
                     Column("effective_from", Date), Column("effective_to", Date))
hr_bonus = _t("hr_bonus", Column("bonus_id", Integer, primary_key=True),
              Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
              Column("fiscal_year", Integer), Column("amount", Float))
hr_benefit_enrollment = _t("hr_benefit_enrollment", Column("enrollment_id", Integer, primary_key=True),
                           Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                           Column("benefit_plan_id", Integer, ForeignKey("hr_benefit_plan.benefit_plan_id")),
                           Column("enrolled_on", Date))
hr_leave_balance = _t("hr_leave_balance", Column("balance_id", Integer, primary_key=True),
                      Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                      Column("leave_type_id", Integer, ForeignKey("hr_leave_type.leave_type_id")),
                      Column("balance_days", Float))
hr_leave_request = _t("hr_leave_request", Column("request_id", Integer, primary_key=True),
                      Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                      Column("leave_type_id", Integer, ForeignKey("hr_leave_type.leave_type_id")),
                      Column("start_date", Date), Column("end_date", Date), Column("status", String(20)))
hr_attendance = _t("hr_attendance", Column("attendance_id", Integer, primary_key=True),
                   Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                   Column("work_date", Date), Column("hours", Float))
hr_employee_skill = _t("hr_employee_skill", Column("id", Integer, primary_key=True),
                       Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                       Column("skill_id", Integer, ForeignKey("hr_skill.skill_id")), Column("proficiency", Integer))
hr_training_enrollment = _t("hr_training_enrollment", Column("id", Integer, primary_key=True),
                            Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                            Column("course_id", Integer, ForeignKey("hr_training_course.course_id")),
                            Column("status", String(20)), Column("completed_on", Date))
hr_certification = _t("hr_certification", Column("certification_id", Integer, primary_key=True),
                      Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                      Column("name", String(160)), Column("issued_on", Date), Column("expires_on", Date))
hr_performance_review = _t("hr_performance_review", Column("review_id", Integer, primary_key=True),
                          Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
                          Column("reviewer_id", Integer, ForeignKey("hr_employee.employee_id")),
                          Column("period", String(12)), Column("rating", Float))
hr_goal = _t("hr_goal", Column("goal_id", Integer, primary_key=True),
             Column("employee_id", Integer, ForeignKey("hr_employee.employee_id")),
             Column("title", String(200)), Column("status", String(20)))
hr_job_opening = _t("hr_job_opening", Column("opening_id", Integer, primary_key=True),
                    Column("job_id", Integer, ForeignKey("hr_job.job_id")),
                    Column("department_id", Integer, ForeignKey("hr_department.department_id")),
                    Column("status", String(20)), Column("opened_on", Date))
hr_candidate = _t("hr_candidate", Column("candidate_id", Integer, primary_key=True),
                  Column("full_name", String(160)), Column("email", String(200)), Column("source", String(60)))
hr_application = _t("hr_application", Column("application_id", Integer, primary_key=True),
                    Column("candidate_id", Integer, ForeignKey("hr_candidate.candidate_id")),
                    Column("opening_id", Integer, ForeignKey("hr_job_opening.opening_id")),
                    Column("stage", String(30)), Column("applied_on", Date))
hr_interview = _t("hr_interview", Column("interview_id", Integer, primary_key=True),
                  Column("application_id", Integer, ForeignKey("hr_application.application_id")),
                  Column("interviewer_id", Integer, ForeignKey("hr_employee.employee_id")),
                  Column("round", Integer), Column("result", String(20)))


def seed(engine: Engine) -> dict:
    Faker.seed(7)
    random.seed(7)
    fake = Faker("en_IN")
    today = date(2026, 6, 30)

    md.drop_all(engine)
    md.create_all(engine)

    locations = [dict(location_id=i + 1, name=c, city=c, country="India")
                 for i, c in enumerate(["Bengaluru", "Mumbai", "Pune", "Gurugram", "Hyderabad", "Chennai"])]
    org_units = [dict(org_unit_id=1, name="Corporate", parent_org_unit_id=None)] + [
        dict(org_unit_id=i + 2, name=n, parent_org_unit_id=1)
        for i, n in enumerate(["Technology", "Commercial", "Operations", "People & Culture"])]
    depts = []
    dnames = ["Executive", "Human Resources", "Finance", "Platform Engineering", "Data Engineering",
              "Field Sales", "Inside Sales", "Customer Success", "Facilities", "Talent Acquisition",
              "HR Operations", "Payroll", "IT Support"]
    for i, n in enumerate(dnames):
        depts.append(dict(department_id=i + 1, name=n, org_unit_id=random.choice([2, 3, 4, 5]),
                          parent_department_id=None if i < 3 else random.choice([1, 2, 3])))
    dept_ids = [d["department_id"] for d in depts]
    cost_centers = [dict(cost_center_id=i + 1, code=f"CC-{1000 + i * 10}", name=d["name"] + " CC",
                         department_id=d["department_id"]) for i, d in enumerate(depts)]
    job_families = [dict(job_family_id=i + 1, name=n) for i, n in enumerate(
        ["Engineering", "Sales", "Operations", "G&A", "Leadership"])]
    jobs = []
    jt = [("Associate", 2), ("Specialist", 3), ("Senior Specialist", 4), ("Lead", 5), ("Manager", 6),
          ("Senior Manager", 7), ("Director", 8), ("Vice President", 9)]
    jid = 1
    for fam in job_families:
        for title, lvl in jt:
            jobs.append(dict(job_id=jid, title=f"{fam['name']} {title}", job_family_id=fam["job_family_id"], level=lvl))
            jid += 1
    job_ids = [j["job_id"] for j in jobs]
    pay_grades = [dict(pay_grade_id=i + 1, code=f"G{i + 1}", min_salary=500000 + i * 400000,
                       max_salary=900000 + i * 700000) for i in range(9)]
    salary_bands = [dict(band_id=i + 1, pay_grade_id=g["pay_grade_id"], currency="INR",
                         midpoint=(g["min_salary"] + g["max_salary"]) / 2) for i, g in enumerate(pay_grades)]
    positions = [dict(position_id=i + 1, title=jobs[i % len(jobs)]["title"], job_id=jobs[i % len(jobs)]["job_id"],
                      department_id=random.choice(dept_ids), is_open=random.random() < 0.1) for i in range(60)]
    pos_ids = [p["position_id"] for p in positions]
    benefit_plans = [dict(benefit_plan_id=i + 1, name=n, category=c, monthly_cost=round(random.uniform(500, 8000), 2))
                     for i, (n, c) in enumerate([("Health Insurance", "Health"), ("Dental", "Health"),
                                                 ("Life Insurance", "Insurance"), ("Meal Card", "Wellness"),
                                                 ("Gym", "Wellness")])]
    leave_types = [dict(leave_type_id=i + 1, name=n, annual_quota=q) for i, (n, q) in enumerate(
        [("Annual", 22), ("Sick", 12), ("Casual", 8), ("Maternity", 180), ("Unpaid", 0)])]
    skills = [dict(skill_id=i + 1, name=n, category=cat) for i, (n, cat) in enumerate(
        [("Python", "Tech"), ("SQL", "Tech"), ("Kubernetes", "Tech"), ("Negotiation", "Sales"),
         ("Forecasting", "Sales"), ("Recruiting", "HR"), ("Payroll", "HR"), ("Leadership", "Soft")])]
    competencies = [dict(competency_id=i + 1, name=n) for i, n in enumerate(
        ["Ownership", "Collaboration", "Customer Focus", "Innovation", "Execution"])]
    courses = [dict(course_id=i + 1, title=t, provider=p, hours=h) for i, (t, p, h) in enumerate(
        [("Data Privacy 101", "Internal", 2), ("Leadership Essentials", "Coursera", 12),
         ("Advanced SQL", "Udemy", 8), ("POSH Compliance", "Internal", 1), ("Cloud Foundations", "AWS", 10)])]

    # employees + hierarchy
    N = 250
    salary_by_level = {2: 650000, 3: 950000, 4: 1350000, 5: 1850000, 6: 2450000, 7: 3400000, 8: 6200000, 9: 9500000}
    employees, comps, hist = [], [], []
    used_email = set()
    ceo = dict(employee_id=1, full_name=fake.name(), email=None, department_id=1, job_id=job_ids[-1],
               position_id=pos_ids[0], manager_id=None, location_id=1, pay_grade_id=9,
               hire_date=date(2015, 4, 1), termination_date=None, status="active")
    employees.append(ceo)
    for eid in range(2, N + 1):
        job = random.choice(jobs)
        lvl = job["level"]
        hire = fake.date_between(date(2018, 1, 1), date(2026, 3, 1))
        terminated = random.random() < 0.09
        employees.append(dict(
            employee_id=eid, full_name=fake.name(), email=None, department_id=random.choice(dept_ids),
            job_id=job["job_id"], position_id=random.choice(pos_ids),
            manager_id=random.randint(1, max(1, eid // 3)), location_id=random.choice([l["location_id"] for l in locations]),
            pay_grade_id=min(9, max(1, lvl)), hire_date=hire,
            termination_date=(fake.date_between(hire, today) if terminated else None),
            status="terminated" if terminated else "active"))
    for e in employees:
        base = e["full_name"].lower().replace(" ", ".").replace("'", "")
        email = f"{base}@client.example"
        i = 2
        while email in used_email:
            email, i = f"{base}{i}@client.example", i + 1
        used_email.add(email)
        e["email"] = email
        lvl = next(j["level"] for j in jobs if j["job_id"] == e["job_id"])
        sal = round(salary_by_level[lvl] * random.uniform(0.9, 1.15), -3)
        comps.append(dict(comp_id=e["employee_id"], employee_id=e["employee_id"], base_salary=float(sal),
                          currency="INR", effective_from=e["hire_date"], effective_to=None))
        hist.append(dict(history_id=e["employee_id"], employee_id=e["employee_id"], job_id=e["job_id"],
                         department_id=e["department_id"], effective_from=e["hire_date"], effective_to=None))
    emp_ids = [e["employee_id"] for e in employees]

    def pick(n, ids):
        return [random.choice(ids) for _ in range(n)]

    bonuses = [dict(bonus_id=i + 1, employee_id=random.choice(emp_ids), fiscal_year=random.choice([2024, 2025]),
                    amount=round(random.uniform(50000, 800000), -3)) for i in range(200)]
    benefit_enr = [dict(enrollment_id=i + 1, employee_id=eid, benefit_plan_id=random.choice([b["benefit_plan_id"] for b in benefit_plans]),
                        enrolled_on=fake.date_between(date(2022, 1, 1), today)) for i, eid in enumerate(pick(300, emp_ids))]
    leave_bal = [dict(balance_id=i + 1, employee_id=e, leave_type_id=lt, balance_days=round(random.uniform(0, 22), 1))
                 for i, (e, lt) in enumerate((eid, lt["leave_type_id"]) for eid in emp_ids for lt in leave_types[:2])]
    leave_req = [dict(request_id=i + 1, employee_id=random.choice(emp_ids),
                      leave_type_id=random.choice([lt["leave_type_id"] for lt in leave_types]),
                      start_date=(s := fake.date_between(date(2025, 1, 1), today)), end_date=s + timedelta(days=random.randint(1, 10)),
                      status=random.choice(["approved", "approved", "pending", "rejected"])) for i in range(300)]
    attendance = [dict(attendance_id=i + 1, employee_id=random.choice(emp_ids),
                       work_date=fake.date_between(date(2026, 4, 1), today), hours=round(random.uniform(6, 9), 1)) for i in range(2000)]
    emp_skill = [dict(id=i + 1, employee_id=e, skill_id=s, proficiency=random.randint(1, 5))
                 for i, (e, s) in enumerate({(random.choice(emp_ids), random.choice([s["skill_id"] for s in skills])) for _ in range(700)})]
    train_enr = [dict(id=i + 1, employee_id=random.choice(emp_ids), course_id=random.choice([c["course_id"] for c in courses]),
                      status=random.choice(["enrolled", "completed", "completed"]),
                      completed_on=fake.date_between(date(2025, 1, 1), today)) for i in range(400)]
    certs = [dict(certification_id=i + 1, employee_id=random.choice(emp_ids), name=random.choice(["AWS SAA", "PMP", "SHRM-CP", "CFA L1"]),
                  issued_on=(iss := fake.date_between(date(2021, 1, 1), today)), expires_on=iss + timedelta(days=1095)) for i in range(180)]
    reviews = [dict(review_id=i + 1, employee_id=random.choice(emp_ids), reviewer_id=random.choice(emp_ids),
                    period=random.choice(["2025-H1", "2025-H2", "2026-H1"]), rating=round(random.uniform(2.5, 5.0), 1)) for i in range(400)]
    goals = [dict(goal_id=i + 1, employee_id=random.choice(emp_ids), title=fake.sentence(nb_words=5),
                  status=random.choice(["on_track", "at_risk", "done"])) for i in range(500)]
    openings = [dict(opening_id=i + 1, job_id=random.choice(job_ids), department_id=random.choice(dept_ids),
                     status=random.choice(["open", "open", "closed"]), opened_on=fake.date_between(date(2025, 6, 1), today)) for i in range(40)]
    candidates = [dict(candidate_id=i + 1, full_name=fake.name(), email=fake.email(),
                       source=random.choice(["LinkedIn", "Referral", "Careers Site", "Agency"])) for i in range(300)]
    applications = [dict(application_id=i + 1, candidate_id=random.choice([c["candidate_id"] for c in candidates]),
                         opening_id=random.choice([o["opening_id"] for o in openings]),
                         stage=random.choice(["applied", "screen", "interview", "offer", "rejected"]),
                         applied_on=fake.date_between(date(2025, 6, 1), today)) for i in range(350)]
    interviews = [dict(interview_id=i + 1, application_id=random.choice([a["application_id"] for a in applications]),
                       interviewer_id=random.choice(emp_ids), round=random.randint(1, 3),
                       result=random.choice(["pass", "fail", "pending"])) for i in range(300)]

    batches = [
        (hr_location, locations), (hr_org_unit, org_units), (hr_department, depts), (hr_cost_center, cost_centers),
        (hr_job_family, job_families), (hr_job, jobs), (hr_pay_grade, pay_grades), (hr_salary_band, salary_bands),
        (hr_position, positions), (hr_benefit_plan, benefit_plans), (hr_leave_type, leave_types), (hr_skill, skills),
        (hr_competency, competencies), (hr_training_course, courses), (hr_employee, employees),
        (hr_employment_history, hist), (hr_compensation, comps), (hr_bonus, bonuses),
        (hr_benefit_enrollment, benefit_enr), (hr_leave_balance, leave_bal), (hr_leave_request, leave_req),
        (hr_attendance, attendance), (hr_employee_skill, emp_skill), (hr_training_enrollment, train_enr),
        (hr_certification, certs), (hr_performance_review, reviews), (hr_goal, goals), (hr_job_opening, openings),
        (hr_candidate, candidates), (hr_application, applications), (hr_interview, interviews),
    ]
    with engine.begin() as conn:
        for table, rows in batches:
            if rows:
                conn.execute(insert(table), rows)

    return {"tables": len(batches), "employees": len(employees),
            "table_names": [t.name for t, _ in batches], "total_rows": sum(len(r) for _, r in batches)}


if __name__ == "__main__":
    from ..config import get_settings
    eng = create_engine(get_settings().source_database_url,
                        connect_args={"check_same_thread": False} if get_settings().source_database_url.startswith("sqlite") else {})
    import json
    print(json.dumps(seed(eng), default=str, indent=2))
