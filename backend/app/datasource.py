"""Live connection handling for configured DataSources (Postgres / SQLite).

Uses SQLAlchemy + psycopg, so the same code introspects Postgres or SQLite by
connection string. Passwords are never returned to the client.
"""
from __future__ import annotations

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine, URL

from . import models


def build_url(ds: models.DataSource) -> URL | str:
    if ds.kind == "postgres":
        query = {"sslmode": ds.sslmode} if ds.sslmode else {}
        return URL.create(
            "postgresql+psycopg",
            username=ds.username, password=ds.password,
            host=ds.host or "localhost", port=ds.port or 5432,
            database=ds.database, query=query,
        )
    if ds.kind == "sqlite":
        return f"sqlite:///{ds.file_path or ds.database}"
    raise ValueError(f"unsupported data source kind: {ds.kind}")


def get_engine(ds: models.DataSource) -> Engine:
    url = build_url(ds)
    # generous connect timeout so Neon / serverless Postgres cold-starts succeed
    connect_args = {"check_same_thread": False} if str(url).startswith("sqlite") else {"connect_timeout": 20}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True, future=True)


def test_connection(ds: models.DataSource) -> dict:
    if ds.kind == "files":
        from pathlib import Path

        from .connectors.documents import list_directory

        root = Path(ds.file_path or "")
        if not root.exists() or not root.is_dir():
            return {"ok": False, "error": f"directory not found: {ds.file_path}"}
        files = list_directory(root)
        return {"ok": True, "files": len(files), "kinds": sorted({f["ext"] for f in files})}
    try:
        insp = inspect(get_engine(ds))
        return {"ok": True, "tables": len(insp.get_table_names()), "views": len(insp.get_view_names())}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:400]}


def list_tables(ds: models.DataSource) -> list[dict]:
    engine = get_engine(ds)
    insp = inspect(engine)
    out: list[dict] = []
    with engine.connect() as conn:
        for name in sorted(insp.get_table_names()):
            cols = insp.get_columns(name)
            pk = set(insp.get_pk_constraint(name).get("constrained_columns") or [])
            try:
                fks = len(insp.get_foreign_keys(name))
            except Exception:
                fks = 0
            try:
                rows = conn.execute(text(f'SELECT COUNT(*) FROM "{name}"')).scalar()
            except Exception:
                rows = None
            out.append({
                "name": name, "kind": "table", "columns": len(cols), "rows": rows,
                "primary_keys": sorted(pk), "foreign_keys": fks,
            })
        for name in sorted(insp.get_view_names()):
            out.append({"name": name, "kind": "view", "columns": len(insp.get_columns(name)),
                        "rows": None, "primary_keys": [], "foreign_keys": 0})
    return out


def to_dict(ds: models.DataSource) -> dict:
    """Public representation — never includes the password."""
    return {
        "id": ds.id, "workspace_id": ds.workspace_id, "kind": ds.kind, "name": ds.name,
        "host": ds.host, "port": ds.port, "database": ds.database, "username": ds.username,
        "sslmode": ds.sslmode, "file_path": ds.file_path, "status": ds.status,
        "status_detail": ds.status_detail, "table_count": ds.table_count,
        "last_tested_at": ds.last_tested_at.isoformat() if ds.last_tested_at else None,
    }
