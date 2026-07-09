"""Data source endpoints — connect a live Postgres, test, introspect, seed."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import datasource as ds_svc
from .. import models
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/datasources", tags=["data-sources"])


class PostgresConn(BaseModel):
    name: str
    host: str = "localhost"
    port: int = 5432
    database: str
    username: str
    password: str = ""
    sslmode: str | None = None


def _ws(db: Session, user: models.User) -> models.Workspace:
    return (db.get(models.Workspace, user.workspace_id) if user.workspace_id else None) or db.scalar(
        select(models.Workspace).order_by(models.Workspace.id))


@router.get("")
def list_datasources(db: Session = Depends(get_db), _=Depends(require("workspace.read"))) -> list[dict]:
    return [ds_svc.to_dict(d) for d in db.scalars(select(models.DataSource).order_by(models.DataSource.id)).all()]


@router.post("/postgres")
def create_postgres(body: PostgresConn, db: Session = Depends(get_db),
                    user: models.User = Depends(require("connector.run"))) -> dict:
    ws = _ws(db, user)
    ds = models.DataSource(workspace_id=ws.id, kind="postgres", name=body.name, host=body.host,
                           port=body.port, database=body.database, username=body.username,
                           password=body.password, sslmode=body.sslmode)
    res = ds_svc.test_connection(ds)
    ds.status = "ok" if res["ok"] else "error"
    ds.status_detail = None if res["ok"] else res.get("error")
    ds.table_count = res.get("tables") if res["ok"] else None
    ds.last_tested_at = datetime.now(timezone.utc)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    out = ds_svc.to_dict(ds)
    out["test"] = res
    return out


@router.post("/{ds_id}/test")
def test(ds_id: int, db: Session = Depends(get_db), _=Depends(require("connector.run"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None:
        raise HTTPException(404, "data source not found")
    res = ds_svc.test_connection(ds)
    ds.status = "ok" if res["ok"] else "error"
    ds.status_detail = None if res["ok"] else res.get("error")
    if res["ok"]:
        ds.table_count = res.get("tables")
    ds.last_tested_at = datetime.now(timezone.utc)
    db.commit()
    return res


@router.get("/{ds_id}/tables")
def tables(ds_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None:
        raise HTTPException(404, "data source not found")
    try:
        return {"data_source": ds_svc.to_dict(ds), "tables": ds_svc.list_tables(ds)}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, str(e)[:300])


@router.post("/{ds_id}/seed-hr")
def seed_hr(ds_id: int, db: Session = Depends(get_db),
            user: models.User = Depends(require("connector.run"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None:
        raise HTTPException(404, "data source not found")
    if ds.kind not in ("postgres", "sqlite"):
        raise HTTPException(400, "seeding is only supported for SQL sources")
    from ..seed.seed_hr30 import seed as seed30

    try:
        summary = seed30(ds_svc.get_engine(ds))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"seed failed: {str(e)[:300]}")
    ds.table_count = summary["tables"]
    ds.status = "ok"
    ds.last_tested_at = datetime.now(timezone.utc)
    db.add(models.AuditLog(actor=user.email, action="datasource.seed_hr", subject=ds.name,
                           detail={"tables": summary["tables"], "rows": summary["total_rows"]}))
    db.commit()
    return summary


@router.delete("/{ds_id}")
def delete_datasource(ds_id: int, db: Session = Depends(get_db),
                      _: models.User = Depends(require("connector.run"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is not None:
        db.delete(ds)
        db.commit()
    return {"deleted": True}
