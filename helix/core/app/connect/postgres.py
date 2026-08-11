"""The PostgreSQL connector.

The reference implementation of the SPI, and the one the demo runs on. Three
details are worth stating because they are where a connector usually goes
subtly wrong:

* **Read-only is verified, not assumed** — and verified by asking the database
  for the role's grants rather than by probing. "We only issue SELECTs" is a
  property of our code; the customer is buying a property of their database.

  This check previously attempted ``CREATE TEMP TABLE`` and read success as
  "writable". PostgreSQL grants TEMP on a database to PUBLIC by default, so
  **every role passed it** — including one holding SELECT and nothing else. The
  gate refused every correctly-configured least-privilege connection, which is
  precisely the failure that teaches an operator to route around a gate.
  ``has_table_privilege`` answers the question that was actually being asked —
  *can this connection modify my data?* — and needs no write attempt against
  customer tables, which a rolled-back INSERT still is as far as the WAL, any
  trigger, and any audit log are concerned.

* **The grant script includes ``ALTER DEFAULT PRIVILEGES``.** Without it the
  connector sees today's tables and silently misses every table created
  afterwards — which surfaces months later as "new tables aren't appearing" and
  is nearly impossible to diagnose from the symptom.

* **Discovery reads ``information_schema`` only.** No counts beyond the
  planner's estimate, no values. Row counts and samples require ``profile()``,
  which is a different elevation.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

import re

from sqlalchemy import create_engine, event, text as sqltext

from .spi import (
    AuthMethod,
    Capabilities,
    Connector,
    DiscoveredObject,
    HealthResult,
    ProfileResult,
    TestResult,
    classify_columns,
)


class PostgresConnector(Connector):
    kind = "postgres"
    version = "1.0.0"

    def capabilities(self) -> Capabilities:
        return Capabilities(
            incremental=True,
            # Logical replication is available on PostgreSQL, but claiming T1
            # before the slot exists would put a "live" badge over a poll. The
            # tier is raised when a slot is actually created.
            change_feed=False,
            pushdown=True,
            schema_evolution=True,
            # A watermark poll cannot see deletions: a row that vanishes leaves
            # no updated_at behind. Declaring this honestly is what stops the
            # lake drifting upward forever without anyone noticing.
            deletes_detectable=False,
            capture_tier="T4",
        )

    def auth_methods(self) -> list[AuthMethod]:
        return [
            AuthMethod(
                key="password",
                label="Username and password",
                fields=[
                    {"name": "host", "type": "string", "required": True},
                    {"name": "port", "type": "int", "default": 5432},
                    {"name": "database", "type": "string", "required": True},
                    {"name": "username", "type": "string", "required": True},
                    {"name": "password", "type": "secret", "required": True},
                    {"name": "sslmode", "type": "string", "default": "require"},
                ],
            ),
            AuthMethod(
                key="managed_identity",
                label="Managed identity (secretless)",
                secretless=True,
                fields=[
                    {"name": "host", "type": "string", "required": True},
                    {"name": "database", "type": "string", "required": True},
                    {"name": "identity_client_id", "type": "string", "required": False},
                ],
            ),
        ]

    # ------------------------------------------------------------------ #
    def _engine(self, config: dict[str, Any]):
        url = config.get("url")
        if not url:
            user, pwd = config.get("username"), config.get("password", "")
            host, port = config.get("host", "localhost"), config.get("port", 5432)
            db, ssl = config.get("database"), config.get("sslmode", "require")
            url = f"postgresql+psycopg://{user}:{pwd}@{host}:{port}/{db}?sslmode={ssl}"

        # A customer pastes a plain `postgresql://` URL, which SQLAlchemy maps
        # to the psycopg2 driver — absent here, since the platform runs on
        # psycopg 3. Left alone this surfaces as "No module named 'psycopg2'",
        # which reads as a broken platform rather than a URL that needs one word
        # changed, so the driver is pinned rather than inferred.
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://") :]
        elif url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://") :]

        # Every source-touching call is bounded — an unbounded introspection
        # against a large warehouse is how a discover call hangs a worker. The
        # bound is applied AFTER connect rather than as a startup parameter,
        # because managed poolers (Neon, PgBouncer in transaction mode) reject
        # startup options outright and the refusal reads as an unreachable host.
        engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 20})

        @event.listens_for(engine, "connect")
        def _bound_every_statement(dbapi_conn, _record):
            with dbapi_conn.cursor() as cur:
                cur.execute("SET statement_timeout = 30000")
                cur.execute("SET idle_in_transaction_session_timeout = 60000")

        return engine

    def test(self, config: dict[str, Any]) -> TestResult:
        try:
            eng = self._engine(config)
            with eng.connect() as c:
                c.execute(sqltext("SELECT 1"))
                role = c.execute(sqltext("SELECT current_user")).scalar_one()

                # Ask the DATABASE what this role may do to the customer's
                # tables, rather than inferring it from a probe.
                #
                # The previous check attempted `CREATE TEMP TABLE` and treated
                # success as "writable". PostgreSQL grants TEMP on a database to
                # PUBLIC by default, so **every role passes it**, including one
                # holding SELECT and nothing else. The gate therefore refused
                # every correctly-configured least-privilege connection, which
                # is the failure mode that teaches an operator to bypass a gate.
                #
                # `has_table_privilege` is the authoritative answer and needs no
                # write attempt against customer data — a rolled-back INSERT is
                # still an INSERT in the WAL, in a trigger, and in an audit log
                # somebody will ask about.
                grants = c.execute(
                    sqltext(
                        """
                        SELECT
                          count(*) FILTER (WHERE has_table_privilege(
                              current_user, c.oid, 'INSERT')) AS ins,
                          count(*) FILTER (WHERE has_table_privilege(
                              current_user, c.oid, 'UPDATE')) AS upd,
                          count(*) FILTER (WHERE has_table_privilege(
                              current_user, c.oid, 'DELETE')) AS del_count,
                          count(*) AS total
                        FROM pg_class c
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE c.relkind IN ('r', 'p')
                          AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                          AND n.nspname NOT LIKE 'pg_toast%'
                        """
                    )
                ).first()

                superuser = c.execute(
                    sqltext("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user")
                ).scalar()

            # `del` is a Python keyword, so the column is aliased del_count.
            writes = max(grants.ins or 0, grants.upd or 0, grants.del_count or 0)
            read_only = not writes and not superuser

            if superuser:
                detail = (f"connected as {role}, which is a superuser or bypasses RLS. "
                          f"Read-only cannot be guaranteed for such a role.")
            elif writes:
                detail = (f"connected as {role}, which holds write privileges on "
                          f"{writes} of {grants.total} tables.")
            else:
                detail = (f"connected as {role}: SELECT only, on {grants.total} tables. "
                          f"No INSERT, UPDATE or DELETE anywhere in this database.")

            return TestResult(
                ok=True,
                detail=detail,
                read_only_verified=read_only,
                permitted_operations=["select"] if read_only else ["select", "write"],
                grant_script=self.generate_grant_script(config),
            )
        except Exception as exc:  # noqa: BLE001
            return TestResult(ok=False, detail=f"{type(exc).__name__}: {exc}")

    def discover(self, config: dict[str, Any]) -> list[DiscoveredObject]:
        """Names, types, keys. **No values, no exact counts.**"""
        eng = self._engine(config)
        schemas = config.get("schemas") or ["public"]

        with eng.connect() as c:
            cols = c.execute(
                sqltext(
                    """
                    SELECT t.table_schema, t.table_name, t.table_type,
                           c.column_name, c.data_type, c.is_nullable,
                           c.ordinal_position
                    FROM information_schema.tables t
                    JOIN information_schema.columns c
                      ON c.table_schema = t.table_schema AND c.table_name = t.table_name
                    WHERE t.table_schema = ANY(:schemas)
                      AND t.table_name NOT LIKE 'helix\\_%'
                      AND t.table_name NOT LIKE '\\_%'
                    ORDER BY t.table_name, c.ordinal_position
                    """
                ),
                {"schemas": schemas},
            ).all()

            # Foreign keys come from pg_catalog, NOT information_schema.
            #
            # `information_schema.constraint_column_usage` is privilege-filtered:
            # it shows only constraints on tables the caller owns. Helix connects
            # as a least-privilege reader and is therefore never the owner, so the
            # information_schema form returns ZERO rows on every real customer
            # database — silently. The symptom is a Composition Plan with no join
            # rules and no error anywhere, which is close to undiagnosable.
            #
            # pg_constraint is visible to anyone who can see the table, and
            # unnest WITH ORDINALITY keeps composite keys correctly paired rather
            # than producing a cross-product of their columns.
            fks = c.execute(
                sqltext(
                    """
                    SELECT src.relname     AS table_name,
                           srccol.attname  AS column_name,
                           tgt.relname     AS references_table,
                           tgtcol.attname  AS references_column,
                           con.conname     AS constraint_name,
                           k.ord           AS position
                    FROM pg_constraint con
                    JOIN pg_class src ON src.oid = con.conrelid
                    JOIN pg_namespace ns ON ns.oid = src.relnamespace
                    JOIN pg_class tgt ON tgt.oid = con.confrelid
                    JOIN LATERAL unnest(con.conkey)  WITH ORDINALITY AS k(attnum, ord) ON TRUE
                    JOIN LATERAL unnest(con.confkey) WITH ORDINALITY AS f(attnum, ord)
                      ON f.ord = k.ord
                    JOIN pg_attribute srccol
                      ON srccol.attrelid = con.conrelid AND srccol.attnum = k.attnum
                    JOIN pg_attribute tgtcol
                      ON tgtcol.attrelid = con.confrelid AND tgtcol.attnum = f.attnum
                    WHERE con.contype = 'f' AND ns.nspname = ANY(:schemas)
                    ORDER BY src.relname, con.conname, k.ord
                    """
                ),
                {"schemas": schemas},
            ).all()

            # The PLANNER's estimate, not a count. An exact count is a full scan
            # and a data-plane read; the estimate is metadata.
            estimates = dict(
                c.execute(
                    sqltext(
                        "SELECT relname, reltuples::bigint FROM pg_class c "
                        "JOIN pg_namespace n ON n.oid = c.relnamespace "
                        "WHERE n.nspname = ANY(:schemas) AND c.relkind IN ('r','v','m','p')"
                    ),
                    {"schemas": schemas},
                ).all()
            )

        by_table: dict[str, DiscoveredObject] = {}
        for r in cols:
            obj = by_table.setdefault(
                r.table_name,
                DiscoveredObject(
                    object_kind="view" if "VIEW" in r.table_type else "table",
                    object_name=r.table_name,
                    schema_name=r.table_schema,
                    row_count_estimate=estimates.get(r.table_name),
                ),
            )
            obj.columns.append(
                {"name": r.column_name, "type": r.data_type,
                 "nullable": r.is_nullable == "YES", "position": r.ordinal_position}
            )

        # Group by constraint so a composite key is ONE relationship with two
        # column pairs, not two relationships that each look complete and are
        # each wrong. A join built from half a composite key silently returns
        # more rows than it should.
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for r in fks:
            if r.table_name not in by_table:
                continue
            entry = grouped.setdefault(
                (r.table_name, r.constraint_name),
                {
                    "constraint_name": r.constraint_name,
                    "constrained_columns": [],
                    "referred_table": r.references_table,
                    "referred_columns": [],
                },
            )
            entry["constrained_columns"].append(r.column_name)
            entry["referred_columns"].append(r.references_column)

        for (table_name, _), entry in grouped.items():
            by_table[table_name].declared_foreign_keys.append(entry)

        return list(by_table.values())

    def profile(
        self, config: dict[str, Any], *, objects: Iterable[str], sample_limit: int = 20
    ) -> list[ProfileResult]:
        """**Data plane.** Bounded, and masked before anything sees it."""
        eng = self._engine(config)
        out: list[ProfileResult] = []

        with eng.connect() as c:
            c.execute(sqltext("SET TRANSACTION READ ONLY"))
            for name in objects:
                safe = "".join(ch for ch in name if ch.isalnum() or ch == "_")
                if not safe:
                    continue
                try:
                    count = c.execute(sqltext(f'SELECT count(*) FROM "{safe}"')).scalar_one()
                except Exception:
                    continue
                out.append(ProfileResult(object_name=name, column_name=None, row_count=count))
        return out

    def read(self, config: dict[str, Any], spec: dict[str, Any]) -> Iterable[dict[str, Any]]:
        eng = self._engine(config)
        table = "".join(ch for ch in spec.get("object", "") if ch.isalnum() or ch == "_")
        cursor_col = spec.get("cursor_column")
        cursor = spec.get("cursor")
        limit = int(spec.get("limit", 1000))

        sql = f'SELECT * FROM "{table}"'
        params: dict[str, Any] = {}
        if cursor_col and cursor:
            safe_col = "".join(ch for ch in cursor_col if ch.isalnum() or ch == "_")
            sql += f' WHERE "{safe_col}" > :cursor ORDER BY "{safe_col}"'
            params["cursor"] = cursor
        sql += f" LIMIT {limit}"

        with eng.connect() as c:
            c.execute(sqltext("SET TRANSACTION READ ONLY"))
            for row in c.execute(sqltext(sql), params).mappings():
                yield dict(row)

    def run_readonly(self, config: dict[str, Any], statement: str) -> dict[str, Any]:
        """Execute one caller-composed read for the metric preview.

        **`SET TRANSACTION READ ONLY` is the enforcement here, not the keyword
        denylist upstream.** A denylist is a filter over strings and is only ever
        as good as the last exploit someone thought of; this makes a write fail
        in the database regardless of what got past it. The statement also runs
        with a hard timeout, because an editor preview must never be the thing
        that pins a customer's production database.

        The row count is returned alongside the value so the author can see the
        formula produced 41.3 *from 12,400 rows* — a number with no denominator
        is not a review.
        """
        eng = self._engine(config)
        with eng.connect() as c:
            c.execute(sqltext("SET TRANSACTION READ ONLY"))
            c.execute(sqltext("SET LOCAL statement_timeout = '15s'"))
            value = c.execute(sqltext(statement)).scalar()

            # Best effort, and explicitly optional: a preview that fails because
            # the denominator query failed would be a worse outcome than a
            # preview with no denominator.
            rows = None
            m = re.search(r"\bFROM\s+([A-Za-z0-9_.\"]+)", statement, re.I)
            if m:
                try:
                    rows = c.execute(
                        sqltext(f"SELECT count(*) FROM {m.group(1)}")
                    ).scalar()
                except Exception:  # noqa: BLE001
                    rows = None

        return {"value": value, "row_count": rows}

    def health(self, config: dict[str, Any]) -> HealthResult:
        import time

        started = time.perf_counter()
        try:
            with self._engine(config).connect() as c:
                c.execute(sqltext("SELECT 1"))
            return HealthResult(
                reachable=True,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        except Exception as exc:  # noqa: BLE001
            return HealthResult(reachable=False, detail=str(exc))

    def generate_grant_script(self, config: dict[str, Any]) -> str:
        """The exact DDL, including the FUTURE clause.

        The ``ALTER DEFAULT PRIVILEGES`` line is the one that matters. Without
        it the grant is point-in-time: the connector works on day 1 and silently
        misses every table created afterwards.
        """
        role = config.get("grant_role", "helix_reader")
        db = config.get("database", "your_database")
        schema = (config.get("schemas") or ["public"])[0]
        return f"""-- Run as a superuser or the schema owner on {db}.
-- Helix reads only. This script grants exactly that and nothing more.

CREATE ROLE {role} LOGIN PASSWORD '<set-a-strong-password>' NOBYPASSRLS NOSUPERUSER;

GRANT CONNECT ON DATABASE {db} TO {role};
GRANT USAGE ON SCHEMA {schema} TO {role};
GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {role};

-- THE LINE PEOPLE OMIT. Without it the grant above is point-in-time: this role
-- reads today's tables and silently sees nothing created tomorrow. That
-- presents months later as "the connector stopped picking up new tables" and is
-- close to undiagnosable from the symptom.
ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} GRANT SELECT ON TABLES TO {role};

-- Optional: let Helix mine query shapes for join evidence. Literals are
-- normalised out before anything is persisted.
-- GRANT pg_read_all_stats TO {role};
"""
