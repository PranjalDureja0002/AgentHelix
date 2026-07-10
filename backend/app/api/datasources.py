"""Data source endpoints — connect a live Postgres, test, introspect, seed."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import datasource as ds_svc
from .. import models
from ..config import DATA_DIR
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


class FilesConn(BaseModel):
    name: str
    directory: str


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


@router.post("/files")
def create_files(body: FilesConn, db: Session = Depends(get_db),
                 user: models.User = Depends(require("connector.run"))) -> dict:
    ws = _ws(db, user)
    ds = models.DataSource(workspace_id=ws.id, kind="files", name=body.name,
                           file_path=body.directory.strip().strip('"'))
    res = ds_svc.test_connection(ds)
    ds.status = "ok" if res["ok"] else "error"
    ds.status_detail = None if res["ok"] else res.get("error")
    ds.table_count = res.get("files") if res["ok"] else None
    ds.last_tested_at = datetime.now(timezone.utc)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    out = ds_svc.to_dict(ds)
    out["test"] = res
    return out


@router.post("/files/upload")
async def upload_files(
    name: str = Form("Uploaded documents"),
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: models.User = Depends(require("connector.run")),
) -> dict:
    """Upload files (or a folder) from the browser → save into a managed directory
    and register it as a Directory data source. The friendly alternative to typing
    a server path."""
    ws = _ws(db, user)
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "docs"
    dest = DATA_DIR / "uploads" / f"{slug}-{uuid.uuid4().hex[:6]}"
    dest.mkdir(parents=True, exist_ok=True)
    saved = 0
    for f in files:
        fn = Path(f.filename or "").name  # flatten any folder paths from webkitdirectory
        if not fn:
            continue
        (dest / fn).write_bytes(await f.read())
        saved += 1
    ds = models.DataSource(workspace_id=ws.id, kind="files", name=name, file_path=str(dest))
    res = ds_svc.test_connection(ds)
    ds.status = "ok" if res["ok"] else "error"
    ds.status_detail = None if res["ok"] else res.get("error")
    ds.table_count = res.get("files") if res["ok"] else saved
    ds.last_tested_at = datetime.now(timezone.utc)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    out = ds_svc.to_dict(ds)
    out["test"] = res
    return out


@router.get("/{ds_id}/files")
def files(ds_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    ds = db.get(models.DataSource, ds_id)
    if ds is None or ds.kind != "files":
        raise HTTPException(404, "files data source not found")
    from ..connectors.documents import list_directory

    return {"data_source": ds_svc.to_dict(ds), "files": list_directory(ds.file_path or "")}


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
