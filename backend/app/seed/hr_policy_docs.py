"""Generate a realistic corpus of HR policy documents (PDF + Excel) for the
"Directory Files" connector — the unstructured half of the HR Production Lake.

Two corpora are produced:

* ``hr_policies_q1_2026/``   — 8 policy PDFs + 2 Excel workbooks (the baseline
  the Context Lake is first compiled from).
* ``hr_amendments_q2_2026/`` — the Q2 amendment pack that is *uploaded live*
  during the demo to exercise Context Ops (supersede / version+link / amend).

Every document carries specific, quotable clauses that tie back to the 31 HR
tables (leave quotas, notice period, pay grades, training, benefits) so that a
Q2 change produces a crisp before/after in the HR Copilot.

Run standalone:  python -m app.seed.hr_policy_docs
"""
from __future__ import annotations

from pathlib import Path

# repo root: app/ -> backend/ -> <repo>
_REPO = Path(__file__).resolve().parents[3]
Q1_DIR = _REPO / "sample_docs" / "hr_policies_q1_2026"
Q2_DIR = _REPO / "sample_docs" / "hr_amendments_q2_2026"

BRAND = "Acme Bharat Technologies Pvt. Ltd."

# The PDF core font is latin-1 only; map common Unicode punctuation to ASCII.
_SUBST = {
    "—": "-", "–": "-", "‘": "'", "’": "'",
    "“": '"', "”": '"', "…": "...", "•": "-", "−": "-",
    " ": " ", "₹": "INR ",
}


def _s(text: str) -> str:
    for k, v in _SUBST.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


# --------------------------------------------------------------------------- #
#  PDF rendering
# --------------------------------------------------------------------------- #
def _pdf_bytes(meta: dict, sections: list[tuple[str, list[str]]]) -> bytes:
    """Render a policy document to PDF bytes with a header, metadata block,
    numbered sections and a footer. ``sections`` is a list of (heading, lines)."""
    from fpdf import FPDF

    class Policy(FPDF):
        def header(self) -> None:
            self.set_font("Helvetica", "B", 8)
            self.set_text_color(120, 124, 130)
            self.cell(0, 6, _s(BRAND.upper()), new_x="LMARGIN", new_y="NEXT")
            self.set_draw_color(220, 223, 228)
            self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
            self.ln(4)

        def footer(self) -> None:
            self.set_y(-14)
            self.set_font("Helvetica", "I", 7.5)
            self.set_text_color(150, 154, 160)
            self.cell(0, 6, _s(f"{meta['title']}  ·  {meta['doc_id']}  ·  {meta['classification']}"), align="L")
            self.cell(0, 6, f"Page {self.page_no()}", align="R")

    pdf = Policy()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # title
    pdf.set_text_color(20, 24, 30)
    pdf.set_font("Helvetica", "B", 18)
    pdf.multi_cell(0, 9, _s(meta["title"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(90, 95, 102)
    pdf.multi_cell(0, 6, _s(meta["subtitle"]), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # metadata block
    pdf.set_fill_color(244, 246, 249)
    pdf.set_draw_color(228, 231, 236)
    rows = [
        ("Document ID", meta["doc_id"], "Version", meta["version"]),
        ("Effective date", meta["effective"], "Review cycle", meta["review"]),
        ("Policy owner", meta["owner"], "Classification", meta["classification"]),
    ]
    pdf.set_font("Helvetica", "", 9.5)
    for a, b, c, d in rows:
        y0 = pdf.get_y()
        pdf.set_text_color(120, 124, 130)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(32, 7, _s(a), border=0)
        pdf.set_text_color(30, 34, 40)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.cell(63, 7, _s(str(b)), border=0)
        pdf.set_text_color(120, 124, 130)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(32, 7, _s(c), border=0)
        pdf.set_text_color(30, 34, 40)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.cell(0, 7, _s(str(d)), border=0, new_x="LMARGIN", new_y="NEXT")
        _ = y0
    pdf.ln(4)

    # sections
    for i, (heading, lines) in enumerate(sections, 1):
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(24, 60, 160)
        pdf.multi_cell(0, 7, _s(f"{i}.  {heading}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.5)
        pdf.set_font("Helvetica", "", 10.5)
        pdf.set_text_color(35, 39, 45)
        for ln in lines:
            if ln.startswith("- "):
                pdf.set_x(pdf.l_margin + 4)
                pdf.multi_cell(0, 6.2, "-  " + _s(ln[2:]), new_x="LMARGIN", new_y="NEXT")
            elif ln == "":
                pdf.ln(1.5)
            else:
                pdf.multi_cell(0, 6.2, _s(ln), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    return bytes(pdf.output())


# --------------------------------------------------------------------------- #
#  Q1 2026 policy corpus (baseline)
# --------------------------------------------------------------------------- #
def _leave_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Leave & Time-Off Policy", subtitle="Governs all categories of paid and unpaid leave for employees in India.",
                doc_id="HR-POL-LEAVE-001", version="3.1 (Q1 2026)", effective="2026-01-01",
                review="Annual", owner="HR Operations", classification="Internal")
    sec = [
        ("Purpose & Scope", [
            "This policy applies to every active employee on the India payroll. It defines leave "
            "entitlements, accrual, approval and carry-forward rules. It works together with the "
            "attendance and compensation policies.",
        ]),
        ("Leave Types & Annual Entitlement", [
            "The following annual quotas apply for the calendar year 2026:",
            "- Annual (Earned) Leave: 22 days per year.",
            "- Sick Leave: 12 days per year.",
            "- Casual Leave: 8 days per year.",
            "- Maternity Leave: 180 days, as per statutory entitlement.",
            "- Unpaid Leave: 0 days quota; granted at management discretion.",
        ]),
        ("Accrual & Carry-Forward", [
            "Annual leave accrues monthly on a pro-rata basis from the date of joining.",
            "- A maximum of 10 unused Annual Leave days may be carried forward into the next year.",
            "- Sick and Casual leave do not carry forward and lapse at year end.",
            "- A terminated employee stops accruing leave on the termination date and is paid out "
            "any unused, carried Annual Leave in the final settlement.",
        ]),
        ("Application & Approval", [
            "- Planned Annual Leave must be applied for at least 7 calendar days in advance.",
            "- Sick Leave beyond 3 consecutive days requires a medical certificate and manager approval.",
            "- All requests are recorded and move through the states: pending, approved or rejected.",
        ]),
        ("Leave Balance", [
            "Each employee's live balance by leave type is maintained in the HR system and is the "
            "single source of truth for available days.",
        ]),
    ]
    return meta, sec


def _notice_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Notice Period & Separation Policy", subtitle="Rules for resignation, notice period, garden leave and final settlement.",
                doc_id="HR-POL-SEP-002", version="2.0 (Q1 2026)", effective="2026-01-01",
                review="Annual", owner="HR Operations", classification="Internal")
    sec = [
        ("Purpose", [
            "This policy establishes the notice period an employee must serve on resignation or "
            "separation, and the final-settlement timeline.",
        ]),
        ("Notice Period", [
            "The notice period is determined by the employee's pay grade at the time of resignation:",
            "- Grade G6 and above (Manager and higher): 60 days.",
            "- Below Grade G6 (Associate to Lead): 30 days.",
            "The notice period begins on the date the resignation is formally accepted by the manager.",
        ]),
        ("Garden Leave & Buyout", [
            "- The Company may, at its discretion, place a departing employee on garden leave for part "
            "or all of the notice period.",
            "- Notice-period buyout may be permitted only with department-head and HR approval.",
        ]),
        ("Final Settlement", [
            "- Full and final settlement is completed within 45 days of the last working day.",
            "- Settlement includes unused carried Annual Leave, pending reimbursements and applicable bonus.",
        ]),
        ("Exit Formalities", [
            "- Return of all assets, knowledge transfer, and exit interview are mandatory before the "
            "last working day.",
        ]),
    ]
    return meta, sec


def _comp_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Compensation & Bonus Policy", subtitle="Pay structure, salary bands, and the annual performance bonus framework.",
                doc_id="HR-POL-COMP-003", version="4.2 (Q1 2026)", effective="2026-01-01",
                review="Annual", owner="Total Rewards", classification="Confidential")
    sec = [
        ("Pay Structure", [
            "Every role maps to one of nine pay grades, G1 (entry) through G9 (Vice President). Each "
            "grade has a defined salary band with a minimum, midpoint and maximum in INR. Base salary "
            "is effective-dated: a salary change opens a new effective period and closes the prior one.",
        ]),
        ("Salary Bands", [
            "- Bands are reviewed annually against market benchmarks.",
            "- An employee's base salary must fall within the band for their grade.",
            "- The authoritative band table is published in 'Salary Bands FY2026.xlsx'.",
        ]),
        ("Annual Performance Bonus", [
            "A discretionary annual bonus is paid once per fiscal year, based on company and individual "
            "performance. Target bonus as a percentage of base salary by grade band:",
            "- Grades G1-G3: 10% target.",
            "- Grades G4-G6: 15% target.",
            "- Grades G7-G9: 25% target.",
        ]),
        ("Payout & Eligibility", [
            "- The bonus for a fiscal year is paid in the following quarter.",
            "- Employees must be active on the payout date to be eligible.",
            "- Bonus amounts are confidential and recorded per employee per fiscal year.",
        ]),
    ]
    return meta, sec


def _remote_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Remote & Hybrid Work Policy", subtitle="Hybrid working model, eligibility and location expectations.",
                doc_id="HR-POL-WORK-004", version="1.3 (Q1 2026)", effective="2026-01-01",
                review="Half-yearly", owner="People & Culture", classification="Internal")
    sec = [
        ("Hybrid Model", [
            "The Company operates a hybrid model. Office-based employees are expected to work:",
            "- 3 days per week from their assigned office location.",
            "- Up to 2 days per week remotely.",
        ]),
        ("Eligibility", [
            "- All confirmed employees are eligible for the hybrid model.",
            "- Fully-remote arrangements require Director (Grade G8) approval and are reviewed quarterly.",
        ]),
        ("Office Locations", [
            "Assigned offices are Bengaluru, Mumbai, Pune, Gurugram, Hyderabad and Chennai. An "
            "employee's assigned location determines the applicable holiday calendar.",
        ]),
        ("Expectations", [
            "- Core collaboration hours are 11:00-16:00 IST.",
            "- Attendance is logged for both office and remote working days.",
        ]),
    ]
    return meta, sec


def _posh_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Prevention of Sexual Harassment (POSH) Policy", subtitle="Compliance with the POSH Act, 2013 — committee, reporting and training.",
                doc_id="HR-POL-POSH-005", version="2.1 (2026)", effective="2026-01-01",
                review="Annual", owner="Legal & Compliance", classification="Internal")
    sec = [
        ("Commitment", [
            "The Company is committed to a workplace free of sexual harassment and complies fully with "
            "the Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013.",
        ]),
        ("Internal Committee (ICC)", [
            "- An Internal Committee is constituted at each office location.",
            "- The ICC investigates complaints confidentially and concludes within 90 days.",
        ]),
        ("Mandatory Training", [
            "- Every employee must complete the 'POSH Compliance' training within 30 days of joining and "
            "annually thereafter.",
            "- Completion is tracked in the training records; non-completion is escalated to the manager.",
        ]),
        ("Reporting", [
            "- Complaints may be raised to any ICC member or via the confidential reporting channel.",
            "- No retaliation against a complainant or witness is tolerated.",
        ]),
    ]
    return meta, sec


def _perf_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Performance Review Guidelines", subtitle="Review cycles, rating scale, calibration and performance improvement.",
                doc_id="HR-POL-PERF-006", version="3.0 (Q1 2026)", effective="2026-01-01",
                review="Annual", owner="People & Culture", classification="Internal")
    sec = [
        ("Review Cycles", [
            "Performance is reviewed twice a year in two half-yearly cycles, denoted H1 (Jan-Jun) and "
            "H2 (Jul-Dec). Each review records the period, the reviewer and a rating.",
        ]),
        ("Rating Scale", [
            "Ratings are on a 1.0 to 5.0 scale:",
            "- 4.5 - 5.0: Outstanding.",
            "- 3.5 - 4.4: Exceeds expectations.",
            "- 2.5 - 3.4: Meets expectations.",
            "- Below 2.5: Below expectations - triggers a Performance Improvement Plan (PIP).",
        ]),
        ("Calibration", [
            "- Ratings are calibrated across teams by the department head before release.",
            "- Goals (OKRs) status - on track, at risk or done - is considered as supporting evidence.",
        ]),
        ("Linkage to Rewards", [
            "- The annual bonus and merit increase reference the latest calibrated rating.",
        ]),
    ]
    return meta, sec


def _learning_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Learning & Development Policy", subtitle="Training entitlements, mandatory courses and certification support.",
                doc_id="HR-POL-LND-007", version="1.4 (Q1 2026)", effective="2026-01-01",
                review="Annual", owner="People & Culture", classification="Internal")
    sec = [
        ("Learning Entitlement", [
            "- Every employee has a target of 40 learning hours per year.",
            "- Courses may be internal or from approved providers (Coursera, Udemy, AWS).",
        ]),
        ("Mandatory Training", [
            "- 'Data Privacy 101' must be completed by every employee annually.",
            "- 'POSH Compliance' is mandatory as per the POSH policy.",
        ]),
        ("Certifications", [
            "- The Company sponsors role-relevant certifications (e.g. AWS SAA, PMP, SHRM-CP, CFA L1).",
            "- Certifications and their expiry dates are tracked; renewals are the employee's responsibility.",
        ]),
        ("Reimbursement", [
            "- External course fees are reimbursed up to INR 50,000 per year on successful completion.",
        ]),
    ]
    return meta, sec


def _benefits_policy_q1() -> tuple[dict, list]:
    meta = dict(title="Employee Benefits Enrollment Guide", subtitle="Benefit plans, categories, monthly cost and enrollment windows.",
                doc_id="HR-POL-BEN-008", version="2.2 (2026)", effective="2026-01-01",
                review="Annual", owner="Total Rewards", classification="Internal")
    sec = [
        ("Available Plans", [
            "The Company offers the following benefit plans:",
            "- Health Insurance (category: Health).",
            "- Dental (category: Health).",
            "- Life Insurance (category: Insurance).",
            "- Meal Card (category: Wellness).",
            "- Gym (category: Wellness).",
        ]),
        ("Eligibility & Enrollment", [
            "- All confirmed employees may enrol in any plan.",
            "- Enrollment is recorded with the plan and the enrollment date.",
            "- The annual open-enrollment window is January; new joiners have 30 days from joining.",
        ]),
        ("Cost Sharing", [
            "- Health Insurance and Life Insurance are fully employer-funded.",
            "- Dental, Meal Card and Gym are partially employee-funded via monthly deduction.",
        ]),
    ]
    return meta, sec


# --------------------------------------------------------------------------- #
#  Q2 2026 amendment pack (uploaded live during the demo)
# --------------------------------------------------------------------------- #
def _notice_policy_q2() -> tuple[dict, list]:
    meta = dict(title="Notice Period & Separation Policy", subtitle="Q2 2026 revision - SUPERSEDES the Q1 2026 version (HR-POL-SEP-002 v2.0).",
                doc_id="HR-POL-SEP-002", version="3.0 (Q2 2026)", effective="2026-04-01",
                review="Annual", owner="HR Operations", classification="Internal")
    sec = [
        ("Change Summary (Q2 2026)", [
            "This revision supersedes version 2.0 (Q1 2026). Key change:",
            "- The notice period for Grade G6 and above is increased from 60 days to 90 days.",
            "- The notice period below Grade G6 is increased from 30 days to 45 days.",
            "- The final-settlement timeline is unchanged at 45 days.",
        ]),
        ("Notice Period (Revised)", [
            "Effective 2026-04-01, the notice period is:",
            "- Grade G6 and above (Manager and higher): 90 days.",
            "- Below Grade G6 (Associate to Lead): 45 days.",
            "Resignations accepted before 2026-04-01 continue under the Q1 2026 notice terms.",
        ]),
        ("Garden Leave & Buyout", [
            "- Garden-leave and buyout provisions from v2.0 remain in force, applied to the revised "
            "notice period.",
        ]),
        ("Final Settlement", [
            "- Full and final settlement remains within 45 days of the last working day.",
        ]),
    ]
    return meta, sec


def _leave_policy_q2() -> tuple[dict, list]:
    meta = dict(title="Leave & Time-Off Policy - Q2 2026 Amendment", subtitle="AMENDS the Q1 2026 Leave Policy (HR-POL-LEAVE-001 v3.1).",
                doc_id="HR-POL-LEAVE-001", version="3.2 (Q2 2026)", effective="2026-04-01",
                review="Annual", owner="HR Operations", classification="Internal")
    sec = [
        ("Change Summary (Q2 2026)", [
            "This amendment updates specific clauses of the Q1 2026 Leave Policy. All other clauses "
            "remain in force.",
            "- Annual (Earned) Leave entitlement increased from 22 days to 24 days per year.",
            "- A new leave type, 'Wellness Leave' (5 days per year), is introduced.",
        ]),
        ("Revised Entitlements", [
            "- Annual (Earned) Leave: 24 days per year (was 22).",
            "- Wellness Leave: 5 days per year - no medical certificate required; cannot be carried forward.",
        ]),
        ("Unchanged Clauses", [
            "- Sick Leave (12), Casual Leave (8), Maternity Leave (180) are unchanged.",
            "- Annual Leave carry-forward remains capped at 10 days.",
        ]),
    ]
    return meta, sec


def _remote_sop_q2() -> tuple[dict, list]:
    meta = dict(title="Hybrid Work - Standard Operating Procedure (SOP)", subtitle="Q2 2026 operational guidance supplementing the Remote & Hybrid Work Policy.",
                doc_id="HR-SOP-WORK-004A", version="1.0 (Q2 2026)", effective="2026-04-01",
                review="Half-yearly", owner="People & Culture", classification="Internal")
    sec = [
        ("Purpose", [
            "This SOP operationalises the Remote & Hybrid Work Policy (HR-POL-WORK-004). It does not "
            "change entitlements; it clarifies process.",
        ]),
        ("Booking Office Days", [
            "- Employees reserve a desk for their 3 in-office days via the facilities portal by Friday "
            "of the preceding week.",
        ]),
        ("Remote-Day Availability", [
            "- On remote days, employees must be reachable during core hours 11:00-16:00 IST and log "
            "attendance as usual.",
        ]),
    ]
    return meta, sec


# --------------------------------------------------------------------------- #
#  Excel workbooks
# --------------------------------------------------------------------------- #
def _salary_bands_xlsx(path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Salary Bands FY2026"
    ws["A1"] = "Salary Bands - FY2026 (INR)"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"{BRAND}  ·  Confidential  ·  Owner: Total Rewards  ·  Effective 2026-01-01"
    ws["A2"].font = Font(italic=True, color="6B6F76")
    header = ["Pay Grade", "Grade Band", "Min Salary (INR)", "Midpoint (INR)", "Max Salary (INR)", "Currency"]
    ws.append([])
    ws.append(header)
    hfill = PatternFill("solid", fgColor="1E3CA0")
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = hfill
        c.alignment = Alignment(horizontal="center")
    bands = ["Entry", "Associate", "Specialist", "Senior", "Lead", "Manager", "Senior Manager", "Director", "Vice President"]
    for i in range(9):
        mn = 500000 + i * 400000
        mx = 900000 + i * 700000
        ws.append([f"G{i + 1}", bands[i], mn, (mn + mx) // 2, mx, "INR"])
    for col, w in zip("ABCDEF", [12, 16, 18, 18, 18, 10]):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=5, min_col=3, max_col=5):
        for c in row:
            c.number_format = "#,##0"
    wb.save(path)


def _holiday_calendar_xlsx(path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Holiday Calendar 2026"
    ws["A1"] = "Public & Company Holiday Calendar - 2026 (India)"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"{BRAND}  ·  Owner: People & Culture  ·  Applies to all office locations"
    ws["A2"].font = Font(italic=True, color="6B6F76")
    header = ["Date", "Day", "Holiday", "Type", "Applicable Locations"]
    ws.append([])
    ws.append(header)
    hfill = PatternFill("solid", fgColor="1E3CA0")
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = hfill
        c.alignment = Alignment(horizontal="left")
    holidays = [
        ("2026-01-01", "Thursday", "New Year's Day", "Gazetted", "All"),
        ("2026-01-14", "Wednesday", "Makar Sankranti / Pongal", "Optional", "Bengaluru, Hyderabad, Chennai"),
        ("2026-01-26", "Monday", "Republic Day", "National", "All"),
        ("2026-03-04", "Wednesday", "Holi", "Gazetted", "Gurugram, Mumbai, Pune"),
        ("2026-04-14", "Tuesday", "Dr. Ambedkar Jayanti", "Gazetted", "All"),
        ("2026-05-01", "Friday", "Maharashtra Day", "Regional", "Mumbai, Pune"),
        ("2026-08-15", "Saturday", "Independence Day", "National", "All"),
        ("2026-08-26", "Wednesday", "Ganesh Chaturthi", "Regional", "Mumbai, Pune"),
        ("2026-10-02", "Friday", "Gandhi Jayanti", "National", "All"),
        ("2026-10-20", "Tuesday", "Dussehra", "Gazetted", "All"),
        ("2026-11-08", "Sunday", "Diwali", "Gazetted", "All"),
        ("2026-12-25", "Friday", "Christmas Day", "Gazetted", "All"),
    ]
    for r in holidays:
        ws.append(list(r))
    for col, w in zip("ABCDE", [14, 12, 30, 12, 42]):
        ws.column_dimensions[col].width = w
    wb.save(path)


# --------------------------------------------------------------------------- #
#  Orchestration
# --------------------------------------------------------------------------- #
_Q1_PDFS = [
    ("Leave_and_TimeOff_Policy_Q1_2026.pdf", _leave_policy_q1),
    ("Notice_Period_and_Separation_Policy_Q1_2026.pdf", _notice_policy_q1),
    ("Compensation_and_Bonus_Policy_Q1_2026.pdf", _comp_policy_q1),
    ("Remote_and_Hybrid_Work_Policy_Q1_2026.pdf", _remote_policy_q1),
    ("POSH_Policy_2026.pdf", _posh_policy_q1),
    ("Performance_Review_Guidelines_Q1_2026.pdf", _perf_policy_q1),
    ("Learning_and_Development_Policy_Q1_2026.pdf", _learning_policy_q1),
    ("Benefits_Enrollment_Guide_2026.pdf", _benefits_policy_q1),
]

_Q2_PDFS = [
    ("Notice_Period_and_Separation_Policy_Q2_2026.pdf", _notice_policy_q2),
    ("Leave_Policy_Q2_2026_Amendment.pdf", _leave_policy_q2),
    ("Hybrid_Work_SOP_Q2_2026.pdf", _remote_sop_q2),
]


def generate(q1_dir: Path | None = None, q2_dir: Path | None = None) -> dict:
    q1 = Path(q1_dir) if q1_dir else Q1_DIR
    q2 = Path(q2_dir) if q2_dir else Q2_DIR
    q1.mkdir(parents=True, exist_ok=True)
    q2.mkdir(parents=True, exist_ok=True)

    q1_files: list[str] = []
    for fname, fn in _Q1_PDFS:
        meta, sec = fn()
        (q1 / fname).write_bytes(_pdf_bytes(meta, sec))
        q1_files.append(fname)

    _salary_bands_xlsx(q1 / "Salary_Bands_FY2026.xlsx")
    q1_files.append("Salary_Bands_FY2026.xlsx")
    _holiday_calendar_xlsx(q1 / "Holiday_Calendar_2026.xlsx")
    q1_files.append("Holiday_Calendar_2026.xlsx")

    q2_files: list[str] = []
    for fname, fn in _Q2_PDFS:
        meta, sec = fn()
        (q2 / fname).write_bytes(_pdf_bytes(meta, sec))
        q2_files.append(fname)

    return {"q1_dir": str(q1), "q1_files": q1_files, "q1_count": len(q1_files),
            "q2_dir": str(q2), "q2_files": q2_files, "q2_count": len(q2_files)}


if __name__ == "__main__":
    import json

    print(json.dumps(generate(), indent=2))
