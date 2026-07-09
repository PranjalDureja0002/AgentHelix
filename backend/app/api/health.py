"""Health & identity endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from .. import __version__, models
from ..config import get_settings
from ..rbac import get_current_user

router = APIRouter(tags=["system"])


@router.get("/")
def root() -> dict:
    s = get_settings()
    return {
        "name": s.app_name,
        "version": __version__,
        "env": s.app_env,
        "docs": "/docs",
        "status": "ok",
    }


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/me")
def me(user: models.User = Depends(get_current_user)) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "workspace_id": user.workspace_id,
        "token_budget": user.token_budget,
    }


@router.get("/personas")
def personas() -> list[dict]:
    """The seeded personas — handy for the dev role switcher in the UI."""
    from ..services import DEFAULT_PERSONAS

    return [{"email": e, "name": n, "role": r} for e, n, r in DEFAULT_PERSONAS]
