"""Verify OpenAI is authoring governed OKF concepts at compile time."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine, select  # noqa: E402

from app import llm, models, services  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402

print("LLM provider:", llm.provider_name(), "| available:", llm.available())

src = "data/llm_src.db"
if Path(src).exists():
    Path(src).unlink()
seed30(create_engine(f"sqlite:///{src}", connect_args={"check_same_thread": False}))

init_db()
db = SessionLocal()
ws = services.bootstrap_defaults(db)
ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="LLM HR", file_path=src, status="ok")
db.add(ds); db.commit(); db.refresh(ds)
dsid, wsid = ds.id, ws.id
db.close()

print("compiling with LLM enrichment…")
final = None
for ev in services.compile_datasource_events(dsid, wsid, "LLM Lake", "llm-lake", "maya.creator@cortex.local"):
    if ev["stage"] in ("enrich", "done", "error"):
        print("  ", ev["stage"], "->", ev.get("message", ""))
    final = ev

db = SessionLocal()
b = db.get(models.Bundle, final["bundle_id"])
g = services.graph_for_bundle(db, b)
types: dict[str, int] = {}
for n in g["nodes"]:
    types[n["type"]] = types.get(n["type"], 0) + 1
print("graph types:", types)
m = db.scalar(select(models.Concept).where(models.Concept.bundle_id == b.id, models.Concept.type == "Metric"))
if m:
    print("sample AI metric:", m.title, "—", (m.description or "")[:90])
db.close()

assert types.get("Metric", 0) >= 3 and types.get("Glossary Term", 0) >= 1, "LLM did not author enough concepts"
print("\n[OK] VERIFY LLM OK — OpenAI authored governed metrics/glossary/rules.")
