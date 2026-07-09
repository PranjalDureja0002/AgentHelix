"""Verify Chunk G (CDC): compile a source → enable triggers → change data +
add a table → incrementally sync the Context Lake."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine  # noqa: E402

from app import cdc, models, services  # noqa: E402
from app import datasource as ds_svc  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402

src = "data/cdc_src.db"
if Path(src).exists():
    Path(src).unlink()
seed30(create_engine(f"sqlite:///{src}", connect_args={"check_same_thread": False}))

init_db()
db = SessionLocal()
ws = services.bootstrap_defaults(db)
ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="CDC HR (test)", file_path=src, status="ok")
db.add(ds)
db.commit()
db.refresh(ds)
dsid, wsid = ds.id, ws.id
db.close()

print("1) compile → Context Lake")
final = None
for ev in services.compile_datasource_events(dsid, wsid, "CDC Lake", "cdc-lake", "maya.creator@cortex.local"):
    final = ev
print("   compiled:", final["concepts"], "concepts,", final["entities"], "entities")

print("2) enable CDC (install triggers)")
db = SessionLocal()
ds = db.get(models.DataSource, dsid)
eng = ds_svc.get_engine(ds)
info = cdc.install_triggers(eng)
state = db.query(models.CdcState).filter_by(datasource_id=dsid).first()
state.enabled = True
state.schema_snapshot = cdc.schema_snapshot(eng)
db.commit()
before_bundle = state.bundle_id
db.close()
print("   triggers on", info["tables"], "tables (", info["dialect"], ")")

print("3) simulate source changes (address change + new hire + NEW table)")
eng2 = create_engine(f"sqlite:///{src}", connect_args={"check_same_thread": False})
with eng2.begin() as conn:
    conn.exec_driver_sql("UPDATE hr_employee SET location_id = 3 WHERE employee_id = 5")
    conn.exec_driver_sql("INSERT INTO hr_employee (employee_id, full_name, email, status) VALUES (99999, 'New Hire', 'new.hire@client.example', 'active')")
    conn.exec_driver_sql("CREATE TABLE hr_policy_doc (policy_id INTEGER PRIMARY KEY, title TEXT, effective_date TEXT)")
    conn.exec_driver_sql("INSERT INTO hr_policy_doc (policy_id, title, effective_date) VALUES (1, 'Remote Work Policy', '2026-01-01')")
eng2.dispose()

_s = SessionLocal()
_st = _s.query(models.CdcState).filter_by(datasource_id=dsid).first()
pend = cdc.pending_count(ds_svc.get_engine(_s.get(models.DataSource, dsid)), _st.watermark or 0)
_s.close()
print("   pending row-changes captured:", pend)

print("4) CDC sync (incremental)")
stages = []
final = None
for ev in services.cdc_sync_events(dsid, "maya.creator@cortex.local"):
    stages.append(ev["stage"])
    if ev["stage"] in ("detect", "apply", "done", "error"):
        print("   ", ev["stage"], "->", ev.get("message", ""))
    final = ev

db = SessionLocal()
b = db.get(models.Bundle, before_bundle)
g = services.graph_for_bundle(db, b)
has_new = any(n["path"] == "tables/hr_policy_doc.md" for n in g["nodes"])
log = (Path(b.path) / "log.md").read_text(encoding="utf-8")
db.close()
print("   graph now:", g["stats"], "| new table node present:", has_new, "| log has cdc.sync:", "cdc.sync" in log)

assert final["stage"] == "done" and has_new and "cdc.sync" in log, "CDC sync did not apply correctly"
print("\n[OK] VERIFY CHUNK G OK — CDC captured changes and incrementally updated the Context Lake.")
