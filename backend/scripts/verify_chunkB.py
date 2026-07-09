"""Verify Chunk B/D: streaming compile of a live source into a Context Lake,
entity derivation, and OKF spec files (index.md + log.md)."""
from __future__ import annotations

import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine  # noqa: E402

from app import models, services  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402

src = "data/chunkb_src.db"
Path("data").mkdir(exist_ok=True)
if Path(src).exists():
    Path(src).unlink()
seed30(create_engine(f"sqlite:///{src}", connect_args={"check_same_thread": False}))

init_db()
db = SessionLocal()
ws = services.bootstrap_defaults(db)
ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="HR SQLite (test)", file_path=src, status="ok")
db.add(ds)
db.commit()
db.refresh(ds)
dsid, wsid = ds.id, ws.id
db.close()

print("streaming compile events:")
stages, final = [], None
for ev in services.compile_datasource_events(dsid, wsid, "HR Context Lake", "hr-context-lake", "maya.creator@cortex.local"):
    stages.append(ev["stage"])
    if ev["stage"] in ("connect", "discover", "entities", "link", "index", "done", "error"):
        print("  ", ev["stage"], "->", ev.get("message", ""))
    final = ev

print("stage counts:", dict(Counter(stages)))
assert final and final["stage"] == "done", "compile did not finish"

db = SessionLocal()
b = db.get(models.Bundle, final["bundle_id"])
print("index.md exists:", os.path.exists(b.path + "/index.md"))
print("log.md exists  :", os.path.exists(b.path + "/log.md"))
g = services.graph_for_bundle(db, b)
types: dict[str, int] = {}
for n in g["nodes"]:
    types[n["type"]] = types.get(n["type"], 0) + 1
print("graph:", g["stats"], "types:", types)
head = Path(b.path + "/log.md").read_text(encoding="utf-8").splitlines()[:6]
print("log.md head:")
for ln in head:
    print("    ", ln)
db.close()
Path(src).unlink()
assert types.get("Entity", 0) >= 8 and g["stats"]["edges"] > 30, "graph not rich enough"
print("\n[OK] VERIFY CHUNK B/D OK")
