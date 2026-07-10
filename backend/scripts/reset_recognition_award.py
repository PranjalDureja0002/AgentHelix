"""Reset the recognition-award demo table: drop it from the source + the lake,
re-baseline the CDC snapshot, then recreate it (with a proper FK) as an EXTERNAL
change awaiting detection. Run with the backend stopped."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import select, text  # noqa: E402

from app import cdc, models  # noqa: E402
from app import datasource as ds_svc  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.services import upsert_concepts  # noqa: E402

db = SessionLocal()
neon = db.scalar(select(models.DataSource).where(models.DataSource.kind == "postgres"))
if not neon:
    print("No postgres data source found."); sys.exit(1)
engine = ds_svc.get_engine(neon)
print(f"source: {neon.name} ({neon.database})")

# 1) drop from the source database
with engine.begin() as c:
    c.execute(text("DROP TABLE IF EXISTS hr_recognition_award CASCADE"))
print("1) dropped hr_recognition_award from the source DB")

# 2) remove it (and any FK-join) from the Context Lake
state = db.scalar(select(models.CdcState).where(models.CdcState.datasource_id == neon.id))
bundle = db.get(models.Bundle, state.bundle_id)
upsert_concepts(db, bundle, [], removed_paths=[
    "tables/hr_recognition_award.md",
    "references/joins/hr_employee__hr_recognition_award.md",
])
print(f"2) removed recognition-award concept + join from the lake ({bundle.name})")

# 3) enable capture + re-baseline the schema snapshot (so the recreate reads as NEW)
state.enabled = True
state.schema_snapshot = cdc.schema_snapshot(engine)
db.commit()
print(f"3) capture enabled; snapshot re-baselined to {len(state.schema_snapshot)} tables (no recognition_award)")

# 4) recreate it in the source — WITH the foreign key — as an external change
with engine.begin() as c:
    c.execute(text(
        "CREATE TABLE hr_recognition_award (award_id INTEGER PRIMARY KEY, "
        "employee_id INTEGER REFERENCES hr_employee(employee_id), "
        "title VARCHAR(200), awarded_on DATE)"))
    emps = c.execute(text("SELECT employee_id FROM hr_employee ORDER BY employee_id LIMIT 3")).fetchall()
    for i, (eid,) in enumerate(emps, 1):
        c.execute(text(
            "INSERT INTO hr_recognition_award (award_id, employee_id, title, awarded_on) "
            "VALUES (:a,:e,:t,:d)"), {"a": i, "e": eid, "t": "Spot Award Q3 2026", "d": "2026-07-10"})
print("4) recreated hr_recognition_award in the source (FK to hr_employee + 3 rows)")

db.close()
print("\nDONE — the table exists in the source but NOT in the lake/snapshot. It will be")
print("detected as 1 schema change on the next Context Pulse status/sync.")
