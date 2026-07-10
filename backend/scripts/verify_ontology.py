"""Verify OKF Ontology v2: join concepts, few-shot examples, nested indexes,
bidirectional cross-links — aligned with the official OKF reference agent."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine, select  # noqa: E402

from app import models  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.hr_policy_docs import Q1_DIR, generate  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402
from app.services import bootstrap_defaults, compile_datasource_events  # noqa: E402

src = Path("data/onto_src.db")
src.parent.mkdir(parents=True, exist_ok=True)
if src.exists():
    src.unlink()
seed30(create_engine(f"sqlite:///{src.as_posix()}", connect_args={"check_same_thread": False}))
generate()

init_db()
db = SessionLocal()
ws = bootstrap_defaults(db)
sql_ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="Onto Source", file_path=str(src), status="ok")
files_ds = models.DataSource(workspace_id=ws.id, kind="files", name="Onto Docs", file_path=str(Q1_DIR), status="ok")
db.add(sql_ds); db.add(files_ds); db.commit(); db.refresh(sql_ds); db.refresh(files_ds)

print("Compiling with Ontology v2 …")
final = None
for ev in compile_datasource_events(sql_ds.id, ws.id, "Onto Lake", "onto-lake", "maya.creator@cortex.local",
                                    doc_datasource_ids=[files_ds.id]):
    if ev["stage"] in ("entities", "done", "error"):
        print("  ", ev["stage"], "->", ev.get("message", ""))
    final = ev
assert final["stage"] == "done", final
bundle = db.get(models.Bundle, final["bundle_id"])
root = Path(bundle.path)

rows = db.scalars(select(models.Concept).where(models.Concept.bundle_id == bundle.id,
                                               models.Concept.is_stub == False)).all()  # noqa: E712
by_type: dict[str, int] = {}
for r in rows:
    by_type[r.type] = by_type.get(r.type, 0) + 1
print("\nConcept types:", by_type)

joins = [r for r in rows if r.path.startswith("references/joins/")]
print(f"Join concepts: {len(joins)} (e.g. {joins[0].path if joins else '—'})")
assert len(joins) >= 10, "expected first-class join concepts"

emp = db.scalar(select(models.Concept).where(models.Concept.bundle_id == bundle.id,
                                             models.Concept.path == "tables/hr_employee.md"))
assert emp, "hr_employee table concept missing"
b = emp.body or ""
print("\nhr_employee sections:", [h for h in ("# Schema", "# Examples", "# Joins", "# Metrics", "# Citations") if h in b])
assert "# Schema" in b and "# Examples" in b, "table missing Schema/Examples"
assert "# Joins" in b, "table missing back-links to joins"
assert "```sql" in b, "table missing few-shot SQL"

# nested indexes on disk
for d in ["", "tables", "references/joins", "documents", "metrics", "entities"]:
    idx = (root / d / "index.md") if d else (root / "index.md")
    exists = idx.exists()
    print(f"  index.md @ '{d or '(root)'}':", "yes" if exists else "MISSING")
    assert exists, f"nested index missing at {d}"
root_idx = (root / "index.md").read_text(encoding="utf-8")
assert "# Subdirectories" in root_idx, "root index missing subdirectories"

ent = db.scalar(select(models.Concept).where(models.Concept.bundle_id == bundle.id,
                                             models.Concept.path == "entities/hr_employee.md"))
if ent:
    print("\nentity hr_employee has Examples:", "# Examples" in (ent.body or ""), "| Metrics:", "# Metrics" in (ent.body or ""))

db.close()
print("\n[OK] VERIFY ONTOLOGY v2 — joins, few-shot examples, nested indexes, bidirectional links all present.")
