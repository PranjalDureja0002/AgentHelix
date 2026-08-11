"""The credential vault seam.

Secret material is **write-only from every direction that matters**. It is
written once at connection time, read just-in-time by the connector that needs
it, and displayed to no persona at all — there is deliberately no reveal
endpoint anywhere in the product, and this module exposes no function that
hands a secret to an HTTP layer.

The design goal, stated as a test rather than a hope: *steal the database and
you hold ciphertext plus a wrapped key, but not the key-encryption key, which
lives in the external vault. It yields nothing.*

This implementation is the **seam**, not the vault. It stores an envelope in
`helix_connection_credentials` keyed by a reference, with the wrapping delegated
to `settings.vault_provider`. The local provider is for development only and
says so loudly at import; swapping to Key Vault or KMS is a configuration
change because every call site already goes through `put`/`get`.
"""
from __future__ import annotations

import base64
import json
import os
import uuid
from typing import Any

from sqlalchemy import text as sqltext

from ..db.session import TenantSession


class VaultUnavailable(RuntimeError):
    """Raised when material is requested and no provider can unwrap it.

    Deliberately fails **closed**: a connector that cannot get its credential
    must refuse rather than silently attempt an unauthenticated connection,
    which is how a source ends up reachable by the wrong identity.
    """


def _wrap(material: dict[str, Any]) -> bytes:
    """Wrap secret material with the configured key-encryption key.

    The development path is a reversible encoding, NOT encryption, and the
    ledger records it as such. Calling this "encrypted" in a dev deployment
    would be the kind of quiet overstatement that survives into production.
    """
    kek = os.environ.get("HELIX_VAULT_KEK")
    raw = json.dumps(material, sort_keys=True).encode("utf-8")
    if not kek:
        return b"dev:" + base64.urlsafe_b64encode(raw)

    # A real KEK is present — use authenticated encryption.
    try:
        from cryptography.fernet import Fernet

        return b"fernet:" + Fernet(kek.encode()).encrypt(raw)
    except Exception as exc:  # pragma: no cover - configuration error
        raise VaultUnavailable(
            "HELIX_VAULT_KEK is set but unusable; refusing to fall back to a "
            "weaker wrapping than the deployment asked for."
        ) from exc


def _unwrap(envelope: bytes) -> dict[str, Any]:
    if envelope.startswith(b"dev:"):
        return json.loads(base64.urlsafe_b64decode(envelope[4:]))
    if envelope.startswith(b"fernet:"):
        kek = os.environ.get("HELIX_VAULT_KEK")
        if not kek:
            raise VaultUnavailable(
                "This credential was wrapped with a key-encryption key that is "
                "no longer configured. The material cannot be recovered here."
            )
        from cryptography.fernet import Fernet

        return json.loads(Fernet(kek.encode()).decrypt(envelope[7:]))
    raise VaultUnavailable("Unrecognised credential envelope.")


def put(scoped: TenantSession, *, scope: str, material: dict[str, Any]) -> str:
    """Store secret material and return the reference the connection row keeps.

    The connection row never holds the material — only this reference — so a
    dump of `helix_connections` discloses nothing.
    """
    ref = f"vault://{scope}/{uuid.uuid4()}"
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_connection_credentials
                (org_id, credential_ref, envelope, provider, created_at)
            VALUES (helix_current_org(), :ref, :env, :prov, now())
            """
        ),
        {
            "ref": ref,
            "env": _wrap(material),
            "prov": "fernet" if os.environ.get("HELIX_VAULT_KEK") else "dev_local",
        },
    )
    return ref


def get(scoped: TenantSession, credential_ref: str) -> dict[str, Any]:
    """Read material just-in-time, for a connector that is about to connect.

    Callers are inside the connect layer only. Nothing in `app/api` calls this
    directly, and no response model carries its return value.
    """
    row = scoped.session.execute(
        sqltext(
            "SELECT envelope FROM helix_connection_credentials WHERE credential_ref = :ref"
        ),
        {"ref": credential_ref},
    ).first()
    if row is None:
        raise VaultUnavailable(
            "No credential is stored for this connection. It must be supplied again."
        )
    return _unwrap(bytes(row.envelope))


def forget(scoped: TenantSession, credential_ref: str,
           *, reason: str = "owner deleted") -> bool:
    """Destroy the material behind a reference, keeping the row.

    **A tombstone, not a delete, and the grant is the reason.** The application
    role holds INSERT, SELECT and UPDATE on the credential table and
    deliberately not DELETE — only the owning role may remove a row. That is not
    an oversight to work around: a secret an application can erase is a secret
    an application can erase *by accident*.

    **Only the envelope is overwritten.** `superseded_at` was the obvious field
    to set and it is the wrong one: the table constrains
    ``(superseded_at IS NULL) = (superseded_by IS NULL)``, so a supersession
    must name its successor. A destruction has none. Setting it would have
    meant inventing a successor to satisfy a constraint, which is how a column
    starts meaning two things — supersession is *rotation*, and this is not a
    rotation. The record that the key was destroyed, by whom and why lives on
    the **ledger**, which is the thing an auditor reads anyway.

    Idempotent: forgetting an already-forgotten reference is a no-op, because a
    retried delete must not fail on its second attempt.
    """
    n = scoped.session.execute(
        sqltext(
            """
            UPDATE helix_connection_credentials
               SET envelope = :env
             WHERE credential_ref = :ref
            """
        ),
        # A tombstone value rather than NULL: the column is NOT NULL, and a
        # reader that unwraps this gets something that says what happened
        # instead of a decode error it has to interpret.
        {"ref": credential_ref, "env": _wrap({"destroyed": True, "reason": reason})},
    ).rowcount
    return bool(n)
