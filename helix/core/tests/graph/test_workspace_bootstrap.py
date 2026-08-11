"""The first object in an empty estate.

A workspace is a control-plane entity and Helix never owns the record, so the
resolver used to derive it from an object already in scope and refuse when there
was none. That is correct when a control plane exists to be asked. Here there is
none — and **nothing anywhere in this product creates a workspace**, so the
refusal's own remediation ("an administrator creates the first workspace") named
an action that does not exist.

The result: an estate with no lakes and no connections could never acquire
either. A brand-new install and a wiped estate look identical to this function,
and both were bricked. These tests are what stop the refusal coming back.
"""

from __future__ import annotations

import uuid

import pytest

from app.api.build_routes import bootstrap_workspace

pytestmark = pytest.mark.graph


def test_the_same_org_always_gets_the_same_workspace():
    """Derived, not random. Two environments bootstrapped from one org agree,
    and a control plane can later reconcile against a value it can recompute
    rather than one it has to be told."""
    org = uuid.UUID("aaaaaaaa-0000-4000-8000-000000000001")
    assert bootstrap_workspace(org) == bootstrap_workspace(org)


def test_it_is_stable_across_processes():
    """Hardcoded rather than computed in the assertion, so a change to the
    namespace or the derivation string fails here instead of silently moving
    every existing estate to a new workspace."""
    org = uuid.UUID("aaaaaaaa-0000-4000-8000-000000000001")
    assert str(bootstrap_workspace(org)) == "39734d70-bea9-5cf9-9e8f-a964beb3e210"


def test_two_orgs_never_share_a_workspace():
    """The whole tenancy model rests on this. A shared bootstrap id would put
    two organisations' first lakes in one workspace."""
    a, b = uuid.uuid4(), uuid.uuid4()
    assert bootstrap_workspace(a) != bootstrap_workspace(b)


def test_it_is_a_version_5_uuid():
    """Derived, and says so. A v4 here would claim to be random when it is not."""
    assert bootstrap_workspace(uuid.uuid4()).version == 5


def test_an_explicit_workspace_still_wins(monkeypatch):
    """The caller holding bindings in more than one workspace has chosen, and
    that choice outranks anything derived."""
    from app.api import build_routes

    chosen = uuid.uuid4()
    assert build_routes._resolve_workspace(None, chosen) == chosen  # type: ignore[arg-type]


def test_an_existing_object_outranks_the_bootstrap():
    """Step 2 before step 3, always. Otherwise an estate whose real workspace
    came from a control plane would start minting a second one beside it."""
    from app.api import build_routes

    existing = uuid.uuid4()
    org = uuid.uuid4()

    class _Row:
        workspace_id = existing

    class _Scoped:
        org_id = org

    build_routes._one = lambda *a, **k: _Row()  # type: ignore[assignment]
    try:
        got = build_routes._resolve_workspace(_Scoped(), None)  # type: ignore[arg-type]
    finally:
        # Restored explicitly: leaving a stub on the module would silently
        # change every other test in the session that touches this file.
        import importlib

        importlib.reload(build_routes)

    assert got == existing
    assert got != bootstrap_workspace(org)
