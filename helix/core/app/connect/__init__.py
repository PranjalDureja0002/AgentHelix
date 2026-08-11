"""Context Connect — the integration fabric.

Two things live here that the rest of the platform depends on:

* **The connector registry.** `get_connector(kind)` and `registry_entries()`
  are the only way a connector is reached. The catalogue the UI renders is
  served from this registry rather than listed in the frontend, so a connector
  that is specified but not installed can never be offered in a wizard that
  will then fail at the test step.
* **The vault seam.** Secret material is written once and read just-in-time by
  the connector that needs it. There is no reveal endpoint anywhere in the
  product, and nothing here returns secret material to a caller outside the
  connect layer.
"""
from __future__ import annotations

from typing import Any

from .fhir import FhirConnector
from .mongodb import MongoConnector
from .mysql import MySQLConnector
from .objectstore import ObjectStoreConnector
from .files import FilesConnector
from .postgres import PostgresConnector
from .spi import (
    AuthMethod,
    Capabilities,
    Connector,
    DiscoveredObject,
    HealthResult,
    ProfileResult,
    SilentFailure,
    TestResult,
    check_discovery_result,
    diff_schema,
    normalise_query_text,
)

#: Everything this deployment can actually connect to, keyed by kind.
#:
#: A connector is registered only when it is importable and functional. The
#: specification names many more sources; those are absent rather than
#: present-and-broken, because an entry here is a promise the wizard makes on
#: the platform's behalf.
_REGISTRY: dict[str, Connector] = {}


def register(kind: str, connector: Connector) -> None:
    _REGISTRY[kind] = connector


def get_connector(kind: str) -> Connector | None:
    return _REGISTRY.get(kind)


def registry_entries() -> list[dict[str, Any]]:
    """The catalogue, as the UI renders it.

    `capabilities` rides on every entry because the wizard must state what a
    source honestly supports before someone binds a lake to it — in particular
    `deletes_detectable`, the flag teams forget and the one whose absence
    silently corrupts a lake as deleted rows linger in the graph forever.
    """
    out: list[dict[str, Any]] = []
    for kind, c in sorted(_REGISTRY.items()):
        caps = c.capabilities()
        methods: list[dict[str, Any]] = []
        for a in c.auth_methods():
            methods.append(
                {
                    # `key`, not `id`. AuthMethod has no `id`, so the getattr
                    # fell through to `str(a)` and served the dataclass repr as
                    # the identifier — which the client then posted back as the
                    # auth method. Auth is method-first: the method's key is the
                    # contract, so it has to be the real one.
                    "key": a.key,
                    "label": getattr(a, "label", a.key),
                    "secretless": bool(getattr(a, "secretless", False)),
                    "fields": [
                        f if isinstance(f, dict) else getattr(f, "__dict__", {"name": str(f)})
                        for f in (getattr(a, "fields", []) or [])
                    ],
                }
            )
        out.append(
            {
                "kind": kind,
                "name": getattr(c, "display_name", kind.replace("_", " ").title()),
                "version": getattr(c, "version", "1.0.0"),
                "package_type": getattr(c, "package_type", "connector"),
                "capabilities": caps.as_dict(),
                "freshness_label": caps.freshness_label(),
                "auth_methods": methods,
                "available": True,
            }
        )
    return out


register("postgres", PostgresConnector())
register("files", FilesConnector())
# An API-shaped source: no catalogue to introspect, capability read from
# the server's own CapabilityStatement rather than assumed.
register("fhir", FhirConnector())
# Implemented against the documented behaviour of each engine, but NOT yet
# exercised against a live server — no MySQL, MongoDB or S3 endpoint was
# reachable from the build machine. Their capability flags are honest and
# their grant scripts are complete; treat them as unproven until one has
# actually connected.
register("mysql", MySQLConnector())
register("mongodb", MongoConnector())
register("s3", ObjectStoreConnector())

__all__ = [
    "AuthMethod",
    "Capabilities",
    "Connector",
    "DiscoveredObject",
    "HealthResult",
    "ProfileResult",
    "SilentFailure",
    "TestResult",
    "check_discovery_result",
    "diff_schema",
    "get_connector",
    "normalise_query_text",
    "register",
    "registry_entries",
]
