"""Generate sample enterprise documents (PDF / XLSX / CSV / TXT) to demonstrate
the document connector. Written to <repo>/data/sample_docs by default.
"""
from __future__ import annotations

import csv
from pathlib import Path

from ..config import DATA_DIR

SAMPLE_DIR = DATA_DIR / "sample_docs"

_LEAVE_POLICY = [
    "Effective 2026-01-01. Owner: HR Operations.",
    "1. Annual leave: 22 days per year for every active employee.",
    "2. Carry-forward: up to 10 unused days into the next year.",
    "3. Leave accrues monthly; a terminated employee stops accruing on the termination date.",
    "4. Sick leave: 12 days per year; manager approval required beyond 3 consecutive days.",
    "5. Compensation during unpaid leave is suspended per the compensation policy.",
]


def generate_sample_docs(target: str | Path | None = None) -> dict:
    out = Path(target) if target else SAMPLE_DIR
    out.mkdir(parents=True, exist_ok=True)
    files: list[str] = []

    # --- HR leave policy PDF (fpdf2) ---
    try:
        from fpdf import FPDF

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.multi_cell(0, 10, "HR Leave Policy v4.2", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", size=11)
        for line in _LEAVE_POLICY:
            pdf.multi_cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
        (out / "hr_leave_policy.pdf").write_bytes(bytes(pdf.output()))
        files.append("hr_leave_policy.pdf")
    except Exception:
        pass

    # --- Compensation bands XLSX (openpyxl) ---
    try:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "Bands"
        ws.append(["Grade", "Job Family", "Min Base (INR)", "Max Base (INR)"])
        for row in [
            ["L2", "Individual Contributor", 600000, 900000],
            ["L3", "Individual Contributor", 850000, 1400000],
            ["L5", "Management", 1600000, 2600000],
            ["L7", "Leadership", 3000000, 4200000],
        ]:
            ws.append(row)
        wb.save(out / "compensation_bands.xlsx")
        files.append("compensation_bands.xlsx")
    except Exception:
        pass

    # --- Headcount CSV ---
    with open(out / "headcount_by_department.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["department", "headcount_2026_06"])
        for d, h in [("Platform Engineering", 22), ("Data Engineering", 18),
                     ("Field Sales", 15), ("Talent Acquisition", 8)]:
            w.writerow([d, h])
    files.append("headcount_by_department.csv")

    # --- Relocation policy TXT ---
    (out / "relocation_policy.txt").write_text(
        "Relocation Policy v2.0\nEffective 2026-01-01.\n\n"
        "Employees at grade L5 and above are eligible for full relocation support. "
        "Dependents are covered for grades L5 and above. Relocation of an active employee "
        "must be approved by the department head.\n",
        encoding="utf-8",
    )
    files.append("relocation_policy.txt")

    return {"path": str(out), "files": files}


if __name__ == "__main__":
    import json

    print(json.dumps(generate_sample_docs(), indent=2))
