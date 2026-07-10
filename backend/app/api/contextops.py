"""Context Ops endpoints — governed, human-in-the-loop incorporation of new /
updated documents into the OKF Context Lake (the unstructured half of CDC)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import contextops, models
from ..config import DATA_DIR
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/contextops", tags=["context-ops"])

_UPLOAD_DIR = DATA_DIR / "contextops_uploads"


def _bundle(db: Session, bundle_id: int | None) -> models.Bundle:
    b = (db.get(models.Bundle, bundle_id) if bundle_id
         else db.scalar(select(models.Bundle).order_by(models.Bundle.id.desc())))
    if b is None:
        raise HTTPException(404, "no compiled Context Lake found — build one first")
    return b


@router.get("/bundles")
def bundles(db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> list[dict]:
    out = []
    for b in db.scalars(select(models.Bundle).order_by(models.Bundle.id)).all():
        docs = db.scalar(select(func.count(models.Concept.id)).where(
            models.Concept.bundle_id == b.id, models.Concept.type == "Document")) or 0
        total = db.scalar(select(func.count(models.Concept.id)).where(
            models.Concept.bundle_id == b.id, models.Concept.is_stub == False)) or 0  # noqa: E712
        out.append({"id": b.id, "name": b.name, "slug": b.slug, "documents": docs, "concepts": total})
    return out


class AnalyzeReq(BaseModel):
    bundle_id: int | None = None
    files_datasource_id: int | None = None
    directory: str | None = None


@router.post("/analyze")
def analyze(body: AnalyzeReq, db: Session = Depends(get_db),
            user: models.User = Depends(require("connector.run"))) -> dict:
    b = _bundle(db, body.bundle_id)
    directory = body.directory
    if body.files_datasource_id:
        ds = db.get(models.DataSource, body.files_datasource_id)
        if ds is None or ds.kind != "files":
            raise HTTPException(404, "files data source not found")
        directory = ds.file_path
    if not directory:
        raise HTTPException(400, "provide a files_datasource_id, directory, or upload files first")
    return contextops.analyze(db, b, directory, user.email)


@router.post("/upload")
async def upload(files: list[UploadFile] = File(...),
                 _: models.User = Depends(require("connector.run"))) -> dict:
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    for old in _UPLOAD_DIR.iterdir():
        try:
            old.unlink()
        except OSError:
            pass
    saved = []
    for f in files:
        dest = _UPLOAD_DIR / Path(f.filename).name
        dest.write_bytes(await f.read())
        saved.append(dest.name)
    return {"directory": str(_UPLOAD_DIR), "files": saved}


class InterpretReq(BaseModel):
    transcript: str = ""
    recommended: str = "version_link"
    incoming: dict = {}
    match: dict | None = None


@router.post("/interpret")
def interpret(body: InterpretReq, _: models.User = Depends(require("connector.run"))) -> dict:
    return contextops.interpret(body.transcript, body.recommended, body.incoming, body.match)


class ApplyReq(BaseModel):
    bundle_id: int | None = None
    file_path: str
    match_path: str | None = None
    strategy: str
    effective_date: str | None = None
    notes: str = ""


@router.post("/apply")
def apply(body: ApplyReq, db: Session = Depends(get_db),
          user: models.User = Depends(require("connector.run"))) -> dict:
    b = _bundle(db, body.bundle_id)
    try:
        res = contextops.apply(db, b, file_path=body.file_path, match_path=body.match_path,
                               strategy=body.strategy, effective_date=body.effective_date,
                               notes=body.notes, actor=user.email)
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e)[:250])
    # if this file came from a watched drop-folder, mark it reviewed
    w = db.scalar(select(models.DocumentWatch).where(models.DocumentWatch.bundle_id == b.id))
    if w:
        fname = Path(body.file_path).name
        sigs = contextops.file_signatures(w.directory)
        if fname in sigs:
            w.seen = {**(w.seen or {}), fname: sigs[fname]}
            db.commit()
    res["bundle_id"] = b.id
    return res


# --------------------------------------------------------------------------- #
#  Watched drop-folder — auto-detect new/updated docs, queue for approval
# --------------------------------------------------------------------------- #
class WatchReq(BaseModel):
    bundle_id: int | None = None
    directory: str


class AckReq(BaseModel):
    bundle_id: int | None = None
    files: list[str] = []


@router.post("/watch")
def set_watch(body: WatchReq, db: Session = Depends(get_db),
              user: models.User = Depends(require("connector.run"))) -> dict:
    b = _bundle(db, body.bundle_id)
    directory = body.directory.strip().strip('"')
    w = db.scalar(select(models.DocumentWatch).where(models.DocumentWatch.bundle_id == b.id))
    if w is None:
        w = models.DocumentWatch(bundle_id=b.id, directory=directory, seen={}, enabled=True)
        db.add(w)
    else:
        w.directory = directory
        w.enabled = True
    w.last_scan_at = datetime.now(timezone.utc)
    db.commit()
    pending, _sigs = contextops.scan_watch(directory, w.seen or {})
    return {"watching": True, "bundle_id": b.id, "directory": directory, "pending": pending}


@router.get("/watch")
def get_watch(bundle_id: int | None = None, db: Session = Depends(get_db),
              _=Depends(require("concept.read"))) -> dict:
    b = _bundle(db, bundle_id)
    w = db.scalar(select(models.DocumentWatch).where(
        models.DocumentWatch.bundle_id == b.id, models.DocumentWatch.enabled == True))  # noqa: E712
    if not w:
        return {"watching": False, "bundle_id": b.id}
    pending, _sigs = contextops.scan_watch(w.directory, w.seen or {})
    w.last_scan_at = datetime.now(timezone.utc)
    db.commit()
    return {"watching": True, "bundle_id": b.id, "directory": w.directory, "pending": pending,
            "last_scan_at": w.last_scan_at.isoformat() if w.last_scan_at else None}


@router.post("/watch/ack")
def ack_watch(body: AckReq, db: Session = Depends(get_db),
              user: models.User = Depends(require("connector.run"))) -> dict:
    b = _bundle(db, body.bundle_id)
    w = db.scalar(select(models.DocumentWatch).where(models.DocumentWatch.bundle_id == b.id))
    if not w:
        raise HTTPException(404, "no watch configured")
    sigs = contextops.file_signatures(w.directory)
    seen = dict(w.seen or {})
    if body.files:
        for f in body.files:
            if f in sigs:
                seen[f] = sigs[f]
    else:
        seen = sigs  # acknowledge everything currently present
    w.seen = seen
    db.commit()
    return {"ok": True}


@router.delete("/watch")
def stop_watch(bundle_id: int | None = None, db: Session = Depends(get_db),
               user: models.User = Depends(require("connector.run"))) -> dict:
    b = _bundle(db, bundle_id)
    w = db.scalar(select(models.DocumentWatch).where(models.DocumentWatch.bundle_id == b.id))
    if w:
        w.enabled = False
        db.commit()
    return {"stopped": True}
