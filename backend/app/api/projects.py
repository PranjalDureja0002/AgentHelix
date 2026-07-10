"""Project compile endpoints — turn a live DataSource into a Context Lake,
streaming progress over Server-Sent Events."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .. import models, services
from ..rbac import require

router = APIRouter(tags=["projects"])


class CompileReq(BaseModel):
    datasource_id: int
    name: str = "HR Context Lake"
    slug: str = "hr-context-lake"
    doc_datasource_ids: list[int] = []


@router.post("/workspaces/{workspace_id}/compile-stream")
def compile_stream(workspace_id: int, body: CompileReq,
                   user: models.User = Depends(require("connector.run"))):
    def gen():
        for ev in services.compile_datasource_events(
            body.datasource_id, workspace_id, body.name, body.slug, user.email,
            doc_datasource_ids=body.doc_datasource_ids,
        ):
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/workspaces/{workspace_id}/compile")
def compile_now(workspace_id: int, body: CompileReq,
                user: models.User = Depends(require("connector.run"))) -> dict:
    last = None
    for ev in services.compile_datasource_events(
        body.datasource_id, workspace_id, body.name, body.slug, user.email,
        doc_datasource_ids=body.doc_datasource_ids,
    ):
        last = ev
    if last and last.get("stage") == "error":
        raise HTTPException(400, last["message"])
    return last or {"stage": "error", "message": "no events"}
