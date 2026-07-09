"""End-to-end Phase 2 verification (fresh DBs → Context-as-Code flows).

Exercises: the document connector (PDF/XLSX/CSV/TXT → linked Document concepts),
OKF export (portable zip + viz.html) + import, product versioning + rollback +
diff, the bi-temporal timeline + as-of query, and the change-request→apply loop.
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

for name in ("platform.db", "source_hr_finance.db"):
    f = ROOT / "data" / name
    if f.exists():
        f.unlink()

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

CREATOR = {"X-User-Email": "maya.creator@cortex.local"}
OWNER = {"X-User-Email": "rahul.owner@cortex.local"}
CONSUMER = {"X-User-Email": "consumer@cortex.local"}

failures: list[str] = []


def check(label: str, cond: bool, extra: str = "") -> None:
    print(f"   [{'ok ' if cond else 'FAIL'}] {label}{(' — ' + extra) if extra else ''}")
    if not cond:
        failures.append(label)


def main() -> None:
    with TestClient(app) as client:
        prod = next(p for p in client.get("/products", headers=CREATOR).json() if p["slug"] == "hr-workforce-360")
        pid, bid = prod["id"], prod["bundle_id"]

        print("1) Document connector (PDF/XLSX/CSV/TXT)")
        before = client.get(f"/bundles/{bid}/graph", headers=CREATOR).json()["stats"]["concepts"]
        docs = client.post("/connectors/documents", json={}, headers=CREATOR).json()
        check("documents ingested", docs.get("documents_added", 0) >= 3, f"{docs.get('documents_added')} files")
        graph = client.get(f"/bundles/{bid}/graph", headers=CREATOR).json()
        doc_nodes = [n for n in graph["nodes"] if n["type"] == "Document"]
        check("Document concepts in graph", len(doc_nodes) >= 3, f"{len(doc_nodes)} docs, {before}→{graph['stats']['concepts']} concepts")
        check("documents linked to entities (edges grew)", graph["stats"]["edges"] > 34)

        print("2) OKF export (portable zip + viz.html)")
        exp = client.get(f"/products/{pid}/export", headers=CREATOR)
        z = zipfile.ZipFile(io.BytesIO(exp.content))
        names = z.namelist()
        check("zip has viz.html + concept .md files", "viz.html" in names and any(n.endswith(".md") for n in names),
              f"{len(names)} entries")
        viz = client.get(f"/bundles/{bid}/viz", headers=CREATOR).text
        check("viz.html is self-contained with graph data", "const G=" in viz and '"nodes"' in viz)

        print("3) OKF import (round-trip)")
        bexp = client.get(f"/bundles/{bid}/export", headers=CREATOR).content
        imp = client.post("/bundles/import",
                          files={"file": ("bundle.zip", bexp, "application/zip")},
                          data={"name": "Imported KB", "slug": "imported-kb"}, headers=CREATOR).json()
        check("re-imported bundle losslessly", imp.get("imported") and imp["concepts"] > 20, f"{imp.get('concepts')} concepts")

        print("4) Versioning + rollback + diff")
        v1 = client.post(f"/products/{pid}/publish", headers=OWNER).json()
        check("published v1.0.0", v1.get("version") == "1.0.0")
        emp = next(c for c in client.get(f"/bundles/{bid}/concepts", headers=CREATOR).json() if c["path"] == "entities/employee.md")
        client.patch(f"/concepts/{emp['id']}", json={"description": "The central HR entity (edited in Phase 2)."}, headers=CREATOR)
        v2 = client.post(f"/products/{pid}/publish", headers=OWNER).json()
        check("published v1.0.1 after edit", v2.get("version") == "1.0.1")
        d = client.get(f"/products/{pid}/diff?va=1.0.0&vb=1.0.1", headers=CREATOR).json()
        check("diff detects the changed concept", "entities/employee.md" in d.get("changed", []), str(d.get("changed")))
        rb = client.post(f"/products/{pid}/rollback", json={"version": "1.0.0"}, headers=OWNER).json()
        check("rollback creates a new version", rb.get("rolled_back") and rb.get("new_version") == "1.0.2")

        print("5) Bi-temporal timeline + as-of")
        tl = client.get("/timeline", headers=CREATOR).json()
        check("timeline returns headcount + salary series", len(tl["headcount"]) >= 12 and len(tl["salary"]) >= 12,
              f"{len(tl['headcount'])} points")
        af = client.get("/asof?date=2025-06-01", headers=CONSUMER).json()
        check("as-of salary query returns a value", (af.get("value") or 0) > 0, f"₹{af.get('value')}")

        print("6) Change-request → apply loop")
        cr = client.post("/change-requests", json={
            "title": "Clarify Active Employee definition", "kind": "edit",
            "concept_path": "glossary/active_employee.md",
            "patch": {"description": "Active = status active AND no termination on/before the reference date (clarified)."},
        }, headers=CONSUMER).json()
        client.post(f"/change-requests/{cr['id']}/resolve", json={"decision": "accept"}, headers=OWNER)
        gl = next(c for c in client.get(f"/bundles/{bid}/concepts", headers=CREATOR).json() if c["path"] == "glossary/active_employee.md")
        detail = client.get(f"/concepts/{gl['id']}", headers=CREATOR).json()
        check("accepted change request applied the edit", "clarified" in (detail["description"] or "").lower())

    print()
    if failures:
        print(f"[FAIL] {len(failures)} check(s) failed: {failures}")
        sys.exit(1)
    print("[OK] VERIFY PHASE 2 OK - Context-as-Code flows green.")


if __name__ == "__main__":
    main()
