"""Cortex — The Semantic Layer · FastAPI application entrypoint.

Run (from the backend/ directory):
    uvicorn app.main:app --reload --port 8000

On first start it auto-provisions a fully working demo: seeds the source DB
(if empty), introspects an OKF bundle, and ensures the HR Workforce 360 Context
Product — so /docs and the UI are immediately populated.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .api import (
    analytics,
    bundles,
    cdc,
    concepts,
    connectors,
    consume,
    contextops,
    datasources,
    governance,
    health,
    io,
    products,
    projects,
    talk,
    timeline,
    workspaces,
)
from .config import get_settings
from .db import SessionLocal, init_db
from .services import ensure_demo_ready


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        ensure_demo_ready(db)
    except Exception:  # never block startup; surface for dev visibility
        import traceback

        traceback.print_exc()
    finally:
        db.close()
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
        "OKF-native enterprise semantic context layer — connect data, compile "
        "governed OKF Context Products, serve Talk-to-Data. (MVP · Phase 1)"
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (health, workspaces, connectors, datasources, bundles, concepts, products, talk,
               governance, io, timeline, projects, cdc, consume, contextops, analytics):
    app.include_router(module.router)
