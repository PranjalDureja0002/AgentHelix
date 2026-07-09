"""End-to-end Phase 0 verification.

Runs the whole pipeline without a live server:
  seed source DB -> init platform DB -> introspect -> draft OKF -> write bundle
  -> index into DB -> build graph -> validate -> then a FastAPI TestClient smoke
  test (incl. an RBAC denial).

Usage:  ./.venv/Scripts/python.exe backend/scripts/verify.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

try:  # keep Windows consoles (cp1252) from choking on UTF-8 output
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import func, select  # noqa: E402

from app import models  # noqa: E402
from app.connectors import build_bundle_concepts  # noqa: E402
from app.db import SessionLocal, get_source_engine, init_db  # noqa: E402
from app.seed import seed_all  # noqa: E402
from app.services import bootstrap_defaults, graph_for_bundle, sync_bundle  # noqa: E402


def main() -> None:
    print("1) seeding source DB ...")
    s = seed_all()
    print(f"   employees={s['employees']}  comp_rows={s['compensation_rows']}  "
          f"gl_rows={s['gl_journal_rows']}  views={s['views']}")

    print("2) init platform DB + bootstrap personas ...")
    init_db()
    db = SessionLocal()
    ws = bootstrap_defaults(db)
    n_users = db.scalar(select(func.count(models.User.id)))
    print(f"   workspace='{ws.slug}'  users={n_users}")

    print("3) introspect source -> draft OKF concepts ...")
    concepts = build_bundle_concepts(get_source_engine(), owner="maya.creator@cortex.local")
    print(f"   drafted {len(concepts)} concepts")

    print("4) sync bundle (materialize files + index into DB) ...")
    res = sync_bundle(db, ws, concepts, name="HR & Finance Knowledge Base",
                      slug="hr-finance-kb", actor="maya.creator@cortex.local")
    print("   " + json.dumps(res, default=str))

    print("5) build knowledge graph from disk ...")
    bundle = db.get(models.Bundle, res["bundle_id"])
    g = graph_for_bundle(db, bundle)
    counts: dict[str, int] = {}
    for node in g["nodes"]:
        counts[node["type"]] = counts.get(node["type"], 0) + 1
    print(f"   stats={g['stats']}")
    print(f"   node types={counts}")

    print("6) index.md (progressive disclosure) — first lines:")
    idx = Path(bundle.path) / "index.md"
    for line in idx.read_text(encoding="utf-8").splitlines()[:16]:
        print(f"     {line}")
    db.close()

    print("7) FastAPI TestClient smoke test ...")
    from fastapi.testclient import TestClient

    from app.main import app

    creator = {"X-User-Email": "maya.creator@cortex.local"}
    consumer = {"X-User-Email": "consumer@cortex.local"}
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        me = client.get("/me", headers=creator).json()
        print(f"   /me -> {me['name']} ({me['role']})")
        r = client.post("/connectors/introspect", json={}, headers=creator)
        rj = r.json()
        print(f"   POST /connectors/introspect -> concepts={rj['concepts']} "
              f"links={rj['links']} stubs={rj['stubs']} conformant={rj['conformant']}")
        bid = rj["bundle_id"]
        gstats = client.get(f"/bundles/{bid}/graph", headers=creator).json()["stats"]
        print(f"   GET /bundles/{bid}/graph -> {gstats}")
        cs = client.get(f"/bundles/{bid}/concepts", headers=creator).json()
        print(f"   GET /bundles/{bid}/concepts -> {len(cs)} concepts")
        denied = client.post("/connectors/introspect", json={}, headers=consumer)
        print(f"   RBAC: consumer introspect -> HTTP {denied.status_code} (expect 403)")
        assert denied.status_code == 403, "RBAC gate failed!"

    print("\n[OK] VERIFY OK - Phase 0 pipeline is green.")


if __name__ == "__main__":
    main()
