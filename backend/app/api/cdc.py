"""Change Data Capture endpoints — enable triggers, poll status, sync changes."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import cdc, models, services
from .. import datasource as ds_svc
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/datasources", tags=["cdc"])


@router.post("/{ds_id}/cdc/enable")
def enable(ds_id: int, db: Session = Depends(get_db),
           user: models.User = Depends(require("connector.run"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None:
        raise HTTPException(404, "data source not found")
    state = db.scalar(select(models.CdcState).where(models.CdcState.datasource_id == ds_id))
    if state is None or not state.bundle_id:
        raise HTTPException(400, "Compile this source into a project first (Projects → Build Context Lake).")
    try:
        engine = ds_svc.get_engine(ds)
        info = cdc.install_triggers(engine)
        state.enabled = True
        state.schema_snapshot = cdc.schema_snapshot(engine)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"could not install CDC triggers: {str(e)[:250]}")
    db.add(models.AuditLog(actor=user.email, action="cdc.enable", subject=ds.name, detail=info))
    db.commit()
    return {"enabled": True, **info}


@router.get("/{ds_id}/cdc/status")
def status(ds_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None:
        raise HTTPException(404, "data source not found")
    state = db.scalar(select(models.CdcState).where(models.CdcState.datasource_id == ds_id))
    if state is None:
        return {"compiled": False, "enabled": False, "pending": 0}
    pending = 0
    schema_changes = 0
    new_tables: list[str] = []
    dropped_tables: list[str] = []
    if state.enabled:
        try:
            from sqlalchemy import inspect as sa_inspect

            engine = ds_svc.get_engine(ds)
            pending = cdc.pending_count(engine, state.watermark or 0)
            # cheap DDL-drift check: compare the live table set to the snapshot
            cur = {t for t in sa_inspect(engine).get_table_names() if not t.startswith("_cortex")}
            prev = set((state.schema_snapshot or {}).keys())
            new_tables = sorted(cur - prev)
            dropped_tables = sorted(prev - cur)
            schema_changes = len(new_tables) + len(dropped_tables)
        except Exception:
            pass
    return {
        "compiled": bool(state.bundle_id), "enabled": state.enabled, "bundle_id": state.bundle_id,
        "watermark": state.watermark or 0, "pending": pending,
        "schema_changes": schema_changes, "new_tables": new_tables, "dropped_tables": dropped_tables,
        "last_sync_at": state.last_sync_at.isoformat() if state.last_sync_at else None,
    }


class DemoChange(BaseModel):
    mode: str = "training"  # training | salary | new_table


@router.post("/{ds_id}/cdc/demo-change")
def demo_change(ds_id: int, body: DemoChange, db: Session = Depends(get_db),
                user: models.User = Depends(require("connector.run"))) -> dict:
    """Make a safe, demonstrable change to the SOURCE database so CDC has
    something to capture — for the live demo (no need to hand-write SQL)."""
    ds = db.get(models.DataSource, ds_id)
    if ds is None or ds.kind not in ("postgres", "sqlite"):
        raise HTTPException(404, "SQL data source not found")
    from sqlalchemy import text

    engine = ds_svc.get_engine(ds)
    try:
        with engine.begin() as conn:
            if body.mode == "training":
                emp = conn.execute(text(
                    "SELECT employee_id, full_name FROM hr_employee WHERE status='active' "
                    "ORDER BY employee_id LIMIT 1")).fetchone()
                cid = (conn.execute(text("SELECT COALESCE(MAX(course_id),0) FROM hr_training_course")).scalar()) or 1
                nid = (conn.execute(text("SELECT COALESCE(MAX(id),0)+1 FROM hr_training_enrollment")).scalar())
                conn.execute(text(
                    "INSERT INTO hr_training_enrollment (id, employee_id, course_id, status, completed_on) "
                    "VALUES (:i,:e,:c,'completed',:d)"),
                    {"i": nid, "e": emp[0], "c": cid, "d": "2026-07-10"})
                return {"ok": True, "mode": "training", "table": "hr_training_enrollment",
                        "employee_id": emp[0], "employee": emp[1],
                        "description": f"Recorded a completed training for {emp[1]} (employee #{emp[0]}) today."}
            if body.mode == "salary":
                row = conn.execute(text(
                    "SELECT c.comp_id, c.employee_id, e.full_name, c.base_salary FROM hr_compensation c "
                    "JOIN hr_employee e ON e.employee_id=c.employee_id WHERE c.effective_to IS NULL "
                    "ORDER BY c.employee_id LIMIT 1")).fetchone()
                new_sal = round(float(row[3]) * 1.12, -3)
                conn.execute(text("UPDATE hr_compensation SET base_salary=:s WHERE comp_id=:i"),
                             {"s": new_sal, "i": row[0]})
                return {"ok": True, "mode": "salary", "table": "hr_compensation",
                        "employee_id": row[1], "employee": row[2],
                        "description": f"Gave {row[2]} a raise: base salary {int(row[3]):,} -> {int(new_sal):,} INR."}
            if body.mode == "new_table":
                conn.execute(text("DROP TABLE IF EXISTS hr_recognition_award"))
                conn.execute(text(
                    "CREATE TABLE hr_recognition_award (award_id INTEGER PRIMARY KEY, "
                    "employee_id INTEGER REFERENCES hr_employee(employee_id), "
                    "title VARCHAR(200), awarded_on DATE)"))
                emps = conn.execute(text(
                    "SELECT employee_id FROM hr_employee ORDER BY employee_id LIMIT 3")).fetchall()
                for i, (eid,) in enumerate(emps, 1):
                    conn.execute(text(
                        "INSERT INTO hr_recognition_award (award_id, employee_id, title, awarded_on) "
                        "VALUES (:a,:e,:t,:d)"),
                        {"a": i, "e": eid, "t": "Spot Award Q3 2026", "d": "2026-07-10"})
                return {"ok": True, "mode": "new_table", "table": "hr_recognition_award",
                        "description": "Added a brand-new table 'hr_recognition_award' with 3 rows — "
                                       "watch CDC model it as a new concept in the lake."}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"demo change failed: {str(e)[:250]}")
    raise HTTPException(400, f"unknown mode: {body.mode}")


@router.post("/{ds_id}/cdc/sync-stream")
def sync_stream(ds_id: int, user: models.User = Depends(require("connector.run"))):
    def gen():
        for ev in services.cdc_sync_events(ds_id, user.email):
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
