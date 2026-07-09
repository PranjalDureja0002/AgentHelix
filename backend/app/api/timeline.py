"""Bi-temporal endpoints — a time series and an 'as-of' query over effective-dated data."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text as sqltext

from .. import models
from ..db import get_source_engine
from ..rbac import require

router = APIRouter(tags=["bi-temporal"])

_ASOF_SALARY = (
    "SELECT AVG(c.base_salary) FROM hr_fact_compensation c "
    "JOIN hr_dim_employee e ON e.employee_id = c.employee_id "
    "WHERE c.effective_from <= :d AND (c.effective_to IS NULL OR c.effective_to > :d) "
    "AND e.status = 'active'"
)


@router.get("/timeline")
def timeline(_=Depends(require("concept.read"))) -> dict:
    """Headcount and (as-of) average base salary across the snapshot months."""
    with get_source_engine().connect() as conn:
        hc = conn.execute(sqltext(
            "SELECT snapshot_date, SUM(headcount) AS hc FROM hr_fact_headcount_snapshot "
            "GROUP BY snapshot_date ORDER BY snapshot_date"
        )).fetchall()
        headcount = [{"period": str(r[0]), "value": int(r[1] or 0)} for r in hc]
        salary = []
        for r in hc:
            d = str(r[0])
            val = conn.execute(sqltext(_ASOF_SALARY), {"d": d}).scalar()
            salary.append({"period": d, "value": round(val or 0)})
    return {"headcount": headcount, "salary": salary}


@router.get("/asof")
def asof(
    date: str = Query(..., description="ISO date, e.g. 2025-06-01"),
    _: models.User = Depends(require("consume")),
) -> dict:
    with get_source_engine().connect() as conn:
        val = conn.execute(sqltext(_ASOF_SALARY), {"d": date}).scalar()
    return {"metric": "average_base_salary", "as_of": date, "value": round(val or 0), "currency": "INR"}
