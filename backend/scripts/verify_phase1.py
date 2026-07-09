"""End-to-end Phase 1 verification (fresh DBs → full governed flow).

Exercises: auto-bootstrap, Context Compiler, Talk-to-Data routing (governed
metric SQL), sensitivity masking (consumer vs owner), unapproved-metric gating,
the Anti-Pattern Shield, golden tests, the publish gate, concept edit+verify,
the Decision Ledger, and the feedback→change-request loop.

Usage:  ./.venv/Scripts/python.exe backend/scripts/verify_phase1.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# fresh state so the updated curated overlay (salary SQL, approved) is picked up
for name in ("platform.db", "source_hr_finance.db"):
    f = ROOT / "data" / name
    if f.exists():
        f.unlink()

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.shield import check_sql  # noqa: E402

CREATOR = {"X-User-Email": "maya.creator@cortex.local"}
OWNER = {"X-User-Email": "rahul.owner@cortex.local"}
CONSUMER = {"X-User-Email": "consumer@cortex.local"}
AUDITOR = {"X-User-Email": "auditor@cortex.local"}

failures: list[str] = []


def check(label: str, cond: bool, extra: str = "") -> None:
    status = "ok " if cond else "FAIL"
    print(f"   [{status}] {label}{(' — ' + extra) if extra else ''}")
    if not cond:
        failures.append(label)


def main() -> None:
    with TestClient(app) as client:
        print("1) auto-bootstrap + product")
        cfg = client.get("/talk/config").json()
        print(f"   gemini_available={cfg['gemini_available']} model={cfg['model']}")
        products = client.get("/products", headers=CREATOR).json()
        check("HR Workforce 360 product exists", any(p["slug"] == "hr-workforce-360" for p in products))
        prod = next(p for p in products if p["slug"] == "hr-workforce-360")
        pid, bid = prod["id"], prod["bundle_id"]

        print("2) Context Compiler (briefing pack)")
        comp = client.get(f"/products/{pid}/compile", headers=CREATOR).json()
        check("compiled pack is small (token budget)", comp["token_estimate"] < 4000,
              f"~{comp['token_estimate']} tokens, {len(comp['metrics'])} metrics")

        print("3) Talk-to-Data — governed routing")
        r1 = client.post("/talk", json={"product_id": pid,
              "question": "What is the active headcount by department?"}, headers=CONSUMER).json()
        check("headcount answered via approved metric", r1["outcome"] == "answered",
              f"source={r1['source']} rows={len(r1.get('rows') or [])}")

        r2 = client.post("/talk", json={"product_id": pid,
              "question": "What is the average base salary of active employees?"}, headers=CONSUMER).json()
        check("confidential salary MASKED for consumer", r2["outcome"] == "masked_sensitivity")

        r3 = client.post("/talk", json={"product_id": pid,
              "question": "What is the average base salary of active employees?"}, headers=OWNER).json()
        check("salary ANSWERED for entitled owner", r3["outcome"] == "answered",
              f"rows={r3.get('rows')}")

        r4 = client.post("/talk", json={"product_id": pid,
              "question": "What is the regretted attrition rate?"}, headers=CONSUMER).json()
        check("unapproved metric GATED", r4["outcome"] == "gated_unapproved")

        print("4) Anti-Pattern Shield (direct)")
        bad = check_sql("SELECT COUNT(*) FROM hr_dim_employee", "active headcount?", [])
        check("shield blocks headcount without status filter", not bad["allowed"],
              str(bad["violations"]))
        good = check_sql(
            "SELECT COUNT(*) FROM hr_dim_employee WHERE status='active' AND termination_date IS NULL",
            "active headcount?", [])
        check("shield allows governed headcount", good["allowed"])

        print("5) Golden tests + publish gate")
        golden = client.post(f"/products/{pid}/golden/run", headers=CREATOR).json()
        check("all golden tests pass", golden["failed"] == 0, f"{golden['passed']}/{golden['total']}")
        pub = client.post(f"/products/{pid}/publish", headers=OWNER).json()
        check("product publishes through the gate", pub.get("published") is True,
              f"version={pub.get('version')}")
        denied = client.post(f"/products/{pid}/publish", headers=CONSUMER)
        check("consumer cannot publish (RBAC 403)", denied.status_code == 403)

        print("6) Concept authoring — edit + HITL verify")
        concepts = client.get(f"/bundles/{bid}/concepts", headers=CREATOR).json()
        target = next(c for c in concepts if c["path"] == "metrics/regretted_attrition_rate.md")
        client.patch(f"/concepts/{target['id']}",
                     json={"description": "Voluntary regretted exits / avg active headcount (annualized)."},
                     headers=CREATOR)
        verified = client.post(f"/concepts/{target['id']}/verify", headers=OWNER).json()
        check("concept verified by owner (HITL)", verified["verified"] is True and verified["status"] == "approved")

        print("7) Decision Ledger + feedback loop")
        ledger = client.get("/ledger", headers=AUDITOR).json()
        check("ledger recorded every answer", len(ledger) >= 4, f"{len(ledger)} entries")
        fb = client.post("/feedback", json={"ledger_id": r1["ledger_id"],
              "title": "Headcount looks off for Field Sales"}, headers=CONSUMER).json()
        check("consumer feedback creates a change request", "change_request_id" in fb)
        crs = client.get("/change-requests", headers=OWNER).json()
        check("owner sees the change request", any(c["id"] == fb["change_request_id"] for c in crs))
        client.post(f"/change-requests/{fb['change_request_id']}/resolve",
                    json={"decision": "accept", "note": "Investigating."}, headers=OWNER)

    print()
    if failures:
        print(f"[FAIL] {len(failures)} check(s) failed: {failures}")
        sys.exit(1)
    print("[OK] VERIFY PHASE 1 OK - all governed flows green.")


if __name__ == "__main__":
    main()
