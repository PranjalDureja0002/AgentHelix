"""Change Data Capture endpoints — enable triggers, poll status, sync changes."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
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
    if state.enabled:
        try:
            pending = cdc.pending_count(ds_svc.get_engine(ds), state.watermark or 0)
        except Exception:
            pending = 0
    return {
        "compiled": bool(state.bundle_id), "enabled": state.enabled, "bundle_id": state.bundle_id,
        "watermark": state.watermark or 0, "pending": pending,
        "last_sync_at": state.last_sync_at.isoformat() if state.last_sync_at else None,
    }


@router.post("/{ds_id}/cdc/sync-stream")
def sync_stream(ds_id: int, user: models.User = Depends(require("connector.run"))):
    def gen():
        for ev in services.cdc_sync_events(ds_id, user.email):
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
