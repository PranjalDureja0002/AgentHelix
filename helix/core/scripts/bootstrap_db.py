"""Bootstrap a PostgreSQL host for the Helix lineage.

Idempotent. Run once per database, as the owner, **on the direct (non-pooled)
endpoint** — DDL and role creation through a transaction pooler is asking for
trouble, and the pooler is for the application path.

What it does, and why each step is not optional:

1. **Installs the six extensions.** ``ltree`` carries ``scope_path``, ``vector``
   carries the finding aid, ``citext``/``pgcrypto``/``btree_gin``/``pg_trgm``
   carry natural keys, digests, and lexical seeding. Missing any one of them is
   a design that silently degrades rather than fails.

2. **Creates the application roles with plain SQL.** This is the step the Neon
   landmine makes load-bearing: roles created through the Console, API or CLI
   are granted ``neon_superuser``, which carries ``BYPASSRLS`` — and that role
   reads every tenant's rows while every policy looks correct. ``CREATE ROLE``
   defaults to ``NOBYPASSRLS``, and the script asserts it afterwards rather than
   trusting the default.

3. **Applies the tenancy conventions** — the fail-closed accessor, the tenancy
   contract function, the domains, and the CI assertion views.

4. **Verifies.** It re-reads what it just created and refuses to report success
   on an application role that can bypass RLS. A bootstrap that says "done" over
   a broken isolation boundary is worse than one that fails.
"""
from __future__ import annotations

import argparse
import secrets
import sys
from pathlib import Path

import psycopg
from psycopg import sql

CORE_ROOT = Path(__file__).resolve().parents[1]
CONVENTIONS_SQL = (
    CORE_ROOT.parents[1] / "shared" / "db-conventions" / "sql" / "00_conventions.sql"
)

EXTENSIONS = ("pgcrypto", "citext", "ltree", "vector", "btree_gin", "pg_trgm")

APP_ROLES = ("helix_app_rw", "helix_app_secrets", "helix_app_ro")


def _direct(url: str) -> str:
    """Neon's pooled endpoint is for the application path, not for DDL."""
    return url.replace("-pooler.", ".")


def bootstrap(owner_url: str, app_password: str, *, quiet: bool = False) -> dict[str, str]:
    log = (lambda *a: None) if quiet else print
    url = _direct(owner_url)
    created: dict[str, str] = {}

    with psycopg.connect(url, connect_timeout=30, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_user")
            db, owner = cur.fetchone()
            log(f"· database {db}, owner {owner}")

            # 1 · extensions
            for ext in EXTENSIONS:
                cur.execute(f'CREATE EXTENSION IF NOT EXISTS "{ext}"')
            log(f"· extensions installed: {', '.join(EXTENSIONS)}")

            # 2 · roles, with plain SQL so NOBYPASSRLS is the default
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'helix_owner'")
            if not cur.fetchone():
                cur.execute("CREATE ROLE helix_owner NOLOGIN NOBYPASSRLS")
                log("· created role helix_owner (NOLOGIN)")

            # CREATE ROLE / ALTER ROLE are utility statements: PostgreSQL does
            # not accept bind parameters in them, so the password has to be a
            # literal. sql.Literal does the quoting and escaping -- never an
            # f-string, on the one statement that sets a credential.
            for role in APP_ROLES:
                ident = sql.Identifier(role)
                pw = sql.Literal(app_password)
                cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
                if cur.fetchone():
                    # Only LOGIN and PASSWORD on the idempotent path.
                    #
                    # Restating NOSUPERUSER requires the SUPERUSER attribute to
                    # change it, which a managed-Postgres owner role does not
                    # have -- so asserting it here would make re-running the
                    # bootstrap fail on a correctly configured database. The
                    # flags are *verified* in step 4 instead, which is the
                    # stronger position anyway: we check what is true rather
                    # than assume what we set.
                    cur.execute(
                        sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(ident, pw)
                    )
                    log(f"· role {role} exists — password reset")
                else:
                    cur.execute(
                        sql.SQL(
                            "CREATE ROLE {} LOGIN NOBYPASSRLS NOSUPERUSER PASSWORD {}"
                        ).format(ident, pw)
                    )
                    log(f"· created role {role}")
                created[role] = app_password

                cur.execute(f'GRANT CONNECT ON DATABASE "{db}" TO "{role}"')
                cur.execute(f'GRANT USAGE ON SCHEMA public TO "{role}"')

            # The owner role owns objects; the app roles never do. Granting the
            # owner group to the connecting user keeps ownership consistent if
            # the host later uses a dedicated migration login.
            cur.execute(f'GRANT helix_owner TO "{owner}"')

            # 3 · conventions
            conventions = CONVENTIONS_SQL.read_text(encoding="utf-8")
            cur.execute(conventions)
            log(f"· applied {CONVENTIONS_SQL.name}")

            # 4 · verify — refuse to report success over a broken boundary
            problems: list[str] = []
            for role in APP_ROLES:
                cur.execute(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = %s",
                    (role,),
                )
                sup, byp = cur.fetchone()
                if byp:
                    problems.append(
                        f"{role} has BYPASSRLS — it reads every tenant's rows "
                        "regardless of any policy. This is the Neon landmine: "
                        "the role was almost certainly created through the "
                        "Console/API/CLI rather than with plain SQL."
                    )
                if sup:
                    problems.append(f"{role} is a superuser — RLS does not apply to it at all.")

            cur.execute("SELECT count(*) FROM pg_proc WHERE proname = 'helix_current_org'")
            if cur.fetchone()[0] == 0:
                problems.append("helix_current_org() was not created")

            cur.execute(
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='public' AND c.relkind='v' AND c.relname LIKE 'helix\\_ci\\_%'"
            )
            log(f"· CI assertion views present: {cur.fetchone()[0]}")

            if problems:
                for p in problems:
                    print(f"  FAIL: {p}", file=sys.stderr)
                raise SystemExit(
                    "bootstrap refused to report success: the isolation boundary "
                    "is not enforceable on this host as configured."
                )

            log("· verified: application roles are NOBYPASSRLS, NOSUPERUSER")

    return created


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("owner_url", help="owner connection string (pooled or direct)")
    ap.add_argument(
        "--app-password",
        default=None,
        help="password for the helix_app_* roles; generated if omitted",
    )
    args = ap.parse_args()

    password = args.app_password or secrets.token_urlsafe(24)
    bootstrap(args.owner_url, password)

    print("\n--- credentials for .env ---")
    print(f"HELIX_APP_PASSWORD={password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
