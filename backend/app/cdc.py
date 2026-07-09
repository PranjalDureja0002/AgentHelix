"""Change Data Capture — realistic, dependency-light (no Kafka).

Installs DB triggers that log every row change to a ``_cortex_cdc_log`` table.
A watermark tracks what's been processed; a sync reads new changes + a schema
diff and incrementally re-derives only the affected OKF concepts. Works on both
PostgreSQL (trigger function) and SQLite (per-op triggers).
"""
from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

CDC_TABLE = "_cortex_cdc_log"


def _user_tables(insp) -> list[str]:
    return [t for t in insp.get_table_names() if not t.startswith("_cortex")]


def install_triggers(engine: Engine) -> dict:
    dialect = engine.dialect.name
    tables = _user_tables(inspect(engine))
    with engine.begin() as conn:
        if dialect.startswith("postgres"):
            conn.exec_driver_sql(
                f"CREATE TABLE IF NOT EXISTS {CDC_TABLE} "
                "(id BIGSERIAL PRIMARY KEY, table_name TEXT, op TEXT, changed_at TIMESTAMPTZ DEFAULT now())")
            conn.exec_driver_sql(
                "CREATE OR REPLACE FUNCTION _cortex_cdc_fn() RETURNS trigger AS $$ "
                "BEGIN INSERT INTO _cortex_cdc_log(table_name, op) VALUES (TG_TABLE_NAME, TG_OP); "
                "RETURN NULL; END; $$ LANGUAGE plpgsql;")
            for t in tables:
                conn.exec_driver_sql(f'DROP TRIGGER IF EXISTS _cdc_{t} ON "{t}"')
                conn.exec_driver_sql(
                    f'CREATE TRIGGER _cdc_{t} AFTER INSERT OR UPDATE OR DELETE ON "{t}" '
                    "FOR EACH ROW EXECUTE FUNCTION _cortex_cdc_fn()")
        else:  # sqlite
            conn.exec_driver_sql(
                f"CREATE TABLE IF NOT EXISTS {CDC_TABLE} "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, table_name TEXT, op TEXT, changed_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            for t in tables:
                for op in ("INSERT", "UPDATE", "DELETE"):
                    trig = f"_cdc_{t}_{op.lower()}"
                    conn.exec_driver_sql(f"DROP TRIGGER IF EXISTS {trig}")
                    conn.exec_driver_sql(
                        f'CREATE TRIGGER {trig} AFTER {op} ON "{t}" '
                        f"BEGIN INSERT INTO {CDC_TABLE}(table_name, op) VALUES ('{t}', '{op}'); END;")
    return {"tables": len(tables), "dialect": dialect}


def read_changes(engine: Engine, since_id: int) -> list[dict]:
    with engine.connect() as conn:
        try:
            rows = conn.execute(
                text(f"SELECT id, table_name, op, changed_at FROM {CDC_TABLE} WHERE id > :s ORDER BY id"),
                {"s": since_id}).fetchall()
        except Exception:
            return []
    return [{"id": r[0], "table": r[1], "op": r[2], "at": str(r[3])} for r in rows]


def pending_count(engine: Engine, since_id: int) -> int:
    with engine.connect() as conn:
        try:
            return conn.execute(text(f"SELECT COUNT(*) FROM {CDC_TABLE} WHERE id > :s"), {"s": since_id}).scalar() or 0
        except Exception:
            return 0


def schema_snapshot(engine: Engine) -> dict:
    insp = inspect(engine)
    return {t: sorted(c["name"] for c in insp.get_columns(t)) for t in _user_tables(insp)}
