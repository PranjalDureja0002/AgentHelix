"""Provision a clean, demo-ready 'HR Production Lake' (Ontology v2 + policy docs)
into a fresh platform DB. Run AFTER wiping data/ and BEFORE starting the backend.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine  # noqa: E402

from app import cdc, models  # noqa: E402
from app import datasource as ds_svc  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.hr_policy_docs import Q1_DIR, generate  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402
from app.services import bootstrap_defaults, compile_datasource_events  # noqa: E402

prod = Path("data/hr_prod.db")
prod.parent.mkdir(parents=True, exist_ok=True)
if prod.exists():
    prod.unlink()
info = seed30(create_engine(f"sqlite:///{prod.as_posix()}", connect_args={"check_same_thread": False}))
generate()
print(f"seeded {info['tables']} tables ({info['total_rows']} rows) + policy docs")

init_db()
db = SessionLocal()
ws = bootstrap_defaults(db)
actor = "maya.creator@cortex.local"

sql_ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="HR Production (SQLite)",
                           file_path=str(prod), status="ok", table_count=info["tables"])
files_ds = models.DataSource(workspace_id=ws.id, kind="files", name="HR Policies (Directory)",
                             file_path=str(Q1_DIR), status="ok")
db.add(sql_ds); db.add(files_ds); db.commit(); db.refresh(sql_ds); db.refresh(files_ds)

print("compiling HR Production Lake …")
final = None
for ev in compile_datasource_events(sql_ds.id, ws.id, "HR Production Lake", "hr-production-lake",
                                    actor, doc_datasource_ids=[files_ds.id]):
    if ev["stage"] in ("done", "error"):
        print("  ", ev["stage"], ev.get("message", ""))
    final = ev

# enable Context Pulse (CDC) so the demo can trigger changes immediately
state = db.scalar(__import__("sqlalchemy").select(models.CdcState).where(
    models.CdcState.datasource_id == sql_ds.id))
if state:
    try:
        cdc.install_triggers(ds_svc.get_engine(sql_ds))
        state.enabled = True
        state.schema_snapshot = cdc.schema_snapshot(ds_svc.get_engine(sql_ds))
        db.commit()
        print("Context Pulse (CDC) enabled on the source")
    except Exception as e:  # noqa: BLE001
        print("CDC enable skipped:", str(e)[:120])

db.close()
print("done — bundle", final.get("bundle_id"), "| concepts", final.get("concepts"), "| documents", final.get("documents"))
