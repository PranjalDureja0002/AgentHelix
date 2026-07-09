"""RBAC skeleton — the Governed Access Plane, MVP-sized.

Dev authentication: the caller identifies itself with an ``X-User-Email`` header
which selects a seeded persona; absent that, we fall back to the admin user.
Real auth (OIDC/JWT) slots in behind ``get_current_user`` without touching the
permission matrix. Every gated action is checked against role via ``require``.
"""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..db import get_db

R = models.Role

# action -> set of roles permitted to perform it
PERMISSIONS: dict[str, set[str]] = {
    "workspace.read":       {R.ADMIN, R.CREATOR, R.OWNER, R.STEWARD, R.CONSUMER, R.AUDITOR},
    "workspace.write":      {R.ADMIN},
    "connector.run":        {R.ADMIN, R.CREATOR},
    "concept.read":         {R.ADMIN, R.CREATOR, R.OWNER, R.STEWARD, R.CONSUMER, R.AUDITOR},
    "concept.write":        {R.ADMIN, R.CREATOR},
    "concept.verify":       {R.ADMIN, R.CREATOR, R.OWNER, R.STEWARD},
    "product.publish":      {R.ADMIN, R.OWNER},
    "changerequest.submit": {R.ADMIN, R.CREATOR, R.OWNER, R.STEWARD, R.CONSUMER},
    "changerequest.resolve": {R.ADMIN, R.OWNER, R.STEWARD},
    "consume":              {R.ADMIN, R.CREATOR, R.OWNER, R.STEWARD, R.CONSUMER},
    "ledger.read":          {R.ADMIN, R.OWNER, R.STEWARD, R.CREATOR, R.AUDITOR},
    "admin":                {R.ADMIN},
}


def get_current_user(
    x_user_email: str | None = Header(default=None, alias="X-User-Email"),
    db: Session = Depends(get_db),
) -> models.User:
    user = None
    if x_user_email:
        user = db.scalar(select(models.User).where(models.User.email == x_user_email))
    if user is None:
        user = db.scalar(
            select(models.User).where(models.User.role == R.ADMIN).order_by(models.User.id)
        )
    if user is None:
        raise HTTPException(status_code=401, detail="No users provisioned. Start the server to bootstrap defaults.")
    return user


def require(action: str):
    """FastAPI dependency factory: enforce that the current user may do ``action``."""

    def _dep(user: models.User = Depends(get_current_user)) -> models.User:
        allowed = PERMISSIONS.get(action, set())
        if user.role not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user.role}' is not permitted to '{action}'.",
            )
        return user

    return _dep
