"""
Fortis Clinical FHIR R4 — the demo's API-shaped source system.

Run:
    python deploy/sources/fhir_service/app.py            # :8200

**Why this exists rather than pointing at a public server.** Two public FHIR
servers were tried first. ``demo.openmrs.org`` sits behind a Cloudflare bot
challenge and returns 403 to any client that is not a browser, so no connector
can read it. ``hapi.fhir.org`` works and paginates correctly — but it serves
other people's synthetic records (``SYN-000002``), which cannot participate in
the Fortis identity collision. A FHIR source whose patients are strangers proves
the connector can parse a Bundle and nothing else.

So this serves **our** fixture, and adds the fourth identifier for the same eight
people:

    fortis_his       patient_id   PAT-000145
    fortis_crm       client_id    CLI-88213
    fortis_billing   holder_name  "SHARMA, RAHUL"
    THIS SERVICE     FHIR id      7f3c1a92-5d4e-4b21-9c8a-11ee20b41a03

**What it is designed to make the connector prove.** A relational connector
introspects a catalogue; there is no catalogue here. A FHIR client discovers
capability by reading ``/metadata`` — a CapabilityStatement listing resource
types and the search parameters each supports. That is the whole point of
including an API source: the connector must handle a source with **no schema to
read**, and it must report its capability flags from what the server actually
declares rather than from what we hope.

Everything below is deliberate:

* **Cursor pagination**, via a ``link`` array with ``relation: "next"``. A
  connector that assumes offset paging silently drops records when the
  underlying set changes mid-scan.
* **``_lastUpdated`` search**, so incremental capture by watermark (tier T4) is
  genuinely possible rather than simulated. ``POST /admin/touch`` moves a
  resource's timestamp so Pulse has a real change to detect.
* **Bearer auth**, because an API source with no auth teaches the connector
  nothing about credential handling.
* **A deliberate gap.** Seven of the eight patients appear here; Joseph Mathew
  does not, because the fixture marks him as predating the clinical system. A
  source that happens to contain everything hides the case where two systems
  disagree about who exists — and "present in the HIS, absent from FHIR" is the
  disagreement a naive inner join resolves by silently dropping the person.
"""

from __future__ import annotations

import base64
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

from fortis_fixture import (  # noqa: E402
    DOCTORS,
    HOSPITALS,
    LAB_RESULTS,
    PATIENTS,
    PATIENTS_BY_KEY,
    VISITS,
)

PORT = 8200
BASE = f"http://127.0.0.1:{PORT}/fhir/R4"

#: The demo credential. A source with no auth teaches the connector nothing, and
#: a source with a real secret cannot live in a repository — so: a token that is
#: obviously a demo token, checked properly.
API_TOKEN = "fortis-demo-token"

app = FastAPI(title="Fortis Clinical FHIR R4", version="1.0.0")

#: Mutable per-resource timestamps. `POST /admin/touch` moves one, which is how
#: the watermark connector gets something real to notice.
_TOUCHED: dict[str, datetime] = {}
_EPOCH = datetime(2026, 6, 1, 9, 0, 0, tzinfo=timezone.utc)


def _last_updated(rid: str, offset_minutes: int = 0) -> datetime:
    return _TOUCHED.get(rid, _EPOCH + timedelta(minutes=offset_minutes))


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


# ---------------------------------------------------------------------------
#  Auth
# ---------------------------------------------------------------------------
def _require_token(authorization: str | None) -> None:
    """Bearer or Basic, because real FHIR estates use both.

    The failure is a FHIR ``OperationOutcome`` rather than a bare 401 body: a
    connector that surfaces the server's own diagnostics gives an operator
    something to act on, and this is the shape it will actually receive.
    """
    if not authorization:
        raise _outcome(401, "login", "No Authorization header was supplied.")
    if authorization.startswith("Bearer "):
        if authorization[7:].strip() == API_TOKEN:
            return
    elif authorization.startswith("Basic "):
        try:
            decoded = base64.b64decode(authorization[6:]).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise _outcome(401, "login", "The Basic credential was not valid base64.") from None
        if decoded.split(":", 1)[-1] == API_TOKEN:
            return
    raise _outcome(401, "login", "The supplied credential was not recognised.")


def _outcome(status: int, code: str, diagnostics: str) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={
            "resourceType": "OperationOutcome",
            "issue": [{"severity": "error", "code": code, "diagnostics": diagnostics}],
        },
    )


@app.exception_handler(HTTPException)
async def _fhir_errors(_: Request, exc: HTTPException) -> JSONResponse:
    body = exc.detail if isinstance(exc.detail, dict) else {
        "resourceType": "OperationOutcome",
        "issue": [{"severity": "error", "code": "processing", "diagnostics": str(exc.detail)}],
    }
    return JSONResponse(status_code=exc.status_code, content=body,
                        media_type="application/fhir+json")


# ---------------------------------------------------------------------------
#  Resource projection — the fixture, as FHIR
# ---------------------------------------------------------------------------
def _patient_resources() -> list[dict[str, Any]]:
    out = []
    for i, p in enumerate(PATIENTS):
        # Two patients deliberately have no clinical-system record.
        if p.openmrs_uuid is None:
            continue
        family, *given = p.full_name.split()[::-1]
        out.append({
            "resourceType": "Patient",
            "id": p.openmrs_uuid,
            "meta": {"lastUpdated": _iso(_last_updated(p.openmrs_uuid, i * 7))},
            "identifier": [
                # The MRN is the ONLY identifier shared with any other system,
                # and it appears on paper rather than in the CRM. Everything
                # else about this record is local to the clinical system.
                {"system": "http://fortishealthcare.in/mrn", "value": p.mrn,
                 "type": {"text": "Medical Record Number"}},
            ],
            "active": True,
            "name": [{"use": "official", "family": family,
                      "given": list(reversed(given)), "text": p.full_name}],
            "telecom": ([{"system": "phone", "value": p.phone_his, "use": "mobile"}]
                        + ([{"system": "email", "value": p.email}] if p.email else [])),
            "gender": {"M": "male", "F": "female"}.get(p.gender, "unknown"),
            "birthDate": p.dob.isoformat(),
            "address": [{"city": p.city, "country": "IN"}],
        })
    return out


def _practitioner_resources() -> list[dict[str, Any]]:
    return [{
        "resourceType": "Practitioner",
        "id": d.doctor_id,
        "meta": {"lastUpdated": _iso(_last_updated(d.doctor_id, i * 3))},
        "identifier": [{"system": "http://nmc.org.in/registration", "value": d.registration_no}],
        "active": True,
        "name": [{"use": "official", "text": d.full_name}],
        "qualification": [{"code": {"text": d.specialisation}}],
    } for i, d in enumerate(DOCTORS)]


def _organization_resources() -> list[dict[str, Any]]:
    return [{
        "resourceType": "Organization",
        "id": hid,
        "meta": {"lastUpdated": _iso(_last_updated(hid, i))},
        "active": True,
        "name": name,
        "address": [{"text": address, "country": "IN"}],
    } for i, (hid, name, address) in enumerate(HOSPITALS)]


def _encounter_resources() -> list[dict[str, Any]]:
    out = []
    for i, v in enumerate(VISITS):
        p = PATIENTS_BY_KEY[v.patient_key]
        if p.openmrs_uuid is None:
            continue
        out.append({
            "resourceType": "Encounter",
            "id": v.visit_id,
            "meta": {"lastUpdated": _iso(_last_updated(v.visit_id, i * 5))},
            "status": "finished",
            "class": {"code": "IMP" if v.is_admission else "AMB",
                      "display": "inpatient encounter" if v.is_admission else "ambulatory"},
            "subject": {"reference": f"Patient/{p.openmrs_uuid}", "display": p.full_name},
            "participant": [{"individual": {"reference": f"Practitioner/{v.doctor_id}"}}],
            "period": {"start": f"{v.visit_date.isoformat()}T09:00:00Z"},
            "reasonCode": [{"coding": [{"system": "http://hl7.org/fhir/sid/icd-10",
                                        "code": v.diagnosis_code, "display": v.diagnosis_text}],
                            "text": v.diagnosis_text}],
            "serviceProvider": {"reference": f"Organization/{v.hospital_id}"},
            "length": ({"value": v.length_of_stay_days, "unit": "d"}
                       if v.length_of_stay_days else None),
        })
    return out


def _observation_resources() -> list[dict[str, Any]]:
    out = []
    for i, l in enumerate(LAB_RESULTS):
        p = PATIENTS_BY_KEY[l.patient_key]
        if p.openmrs_uuid is None:
            continue
        out.append({
            "resourceType": "Observation",
            "id": l.result_id,
            "meta": {"lastUpdated": _iso(_last_updated(l.result_id, i * 11))},
            "status": "final",
            "category": [{"coding": [{"code": "laboratory", "display": "Laboratory"}]}],
            "code": {"text": l.test_name},
            "subject": {"reference": f"Patient/{p.openmrs_uuid}", "display": p.full_name},
            "encounter": {"reference": f"Encounter/{l.visit_id}"},
            "effectiveDateTime": f"{l.taken_on.isoformat()}T08:30:00Z",
            "valueQuantity": {"value": float(l.value), "unit": l.unit},
            "referenceRange": [{"text": l.reference_range}] if l.reference_range else None,
        })
    return out


RESOURCES = {
    "Patient": _patient_resources,
    "Practitioner": _practitioner_resources,
    "Organization": _organization_resources,
    "Encounter": _encounter_resources,
    "Observation": _observation_resources,
}


# ---------------------------------------------------------------------------
#  Bundles
# ---------------------------------------------------------------------------
def _bundle(kind: str, entries: list[dict], *, offset: int, count: int,
            total: int, params: dict[str, Any]) -> dict:
    """A searchset Bundle with a real `next` cursor.

    `next` is emitted only when there IS a next page. A server that always emits
    it produces a connector that never terminates, and that bug does not appear
    until a source is large enough to page.
    """
    qs = "&".join(f"{k}={v}" for k, v in params.items() if v is not None)
    links = [{"relation": "self", "url": f"{BASE}/{kind}?{qs}&_offset={offset}&_count={count}"}]
    if offset + count < total:
        links.append({"relation": "next",
                      "url": f"{BASE}/{kind}?{qs}&_offset={offset + count}&_count={count}"})
    return {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": total,
        "link": links,
        "entry": [{"fullUrl": f"{BASE}/{kind}/{r['id']}", "resource": _strip(r)} for r in entries],
    }


def _strip(resource: dict) -> dict:
    """Drop null-valued keys. FHIR forbids an element present with a null value,
    and a connector validating against the spec will reject the payload."""
    return {k: v for k, v in resource.items() if v is not None}


# ---------------------------------------------------------------------------
#  Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
def health() -> dict:
    """Unauthenticated on purpose — a health probe that needs a credential is a
    health probe that fails for the wrong reason."""
    return {"status": "ok", "service": "fortis-fhir", "fhir_version": "4.0.1",
            "resources": {k: len(v()) for k, v in RESOURCES.items()}}


@app.get("/fhir/R4/metadata")
def capability_statement() -> JSONResponse:
    """The CapabilityStatement — how a client discovers a source with no schema.

    This is the FHIR analogue of introspecting a relational catalogue, and it is
    what the connector's ``discover()`` must read. Note that it declares the
    search parameters each resource supports: a connector should report
    ``incremental=True`` only because ``_lastUpdated`` appears here, never
    because FHIR servers usually support it.
    """
    return JSONResponse(
        media_type="application/fhir+json",
        content={
            "resourceType": "CapabilityStatement",
            "status": "active",
            "date": _iso(_EPOCH),
            "publisher": "Fortis Healthcare Limited",
            "kind": "instance",
            "software": {"name": "Fortis Clinical FHIR", "version": "1.0.0"},
            "fhirVersion": "4.0.1",
            "format": ["application/fhir+json"],
            "rest": [{
                "mode": "server",
                "security": {"service": [{"text": "Bearer token"}]},
                "resource": [{
                    "type": name,
                    "interaction": [{"code": "read"}, {"code": "search-type"}],
                    "searchParam": [
                        {"name": "_lastUpdated", "type": "date",
                         "documentation": "Incremental capture by watermark."},
                        {"name": "_count", "type": "number"},
                        {"name": "_offset", "type": "number"},
                    ],
                } for name in RESOURCES],
            }],
        },
    )


@app.get("/fhir/R4/{resource_type}")
def search(
    resource_type: str,
    _count: int = Query(50, ge=1, le=500),
    _offset: int = Query(0, ge=0),
    _lastUpdated: str | None = Query(None, description="e.g. gt2026-06-01T00:00:00Z"),
    authorization: str | None = Header(None),
) -> JSONResponse:
    _require_token(authorization)
    if resource_type not in RESOURCES:
        raise _outcome(404, "not-supported",
                       f"Resource type '{resource_type}' is not supported by this server. "
                       f"Supported: {', '.join(sorted(RESOURCES))}.")

    items = RESOURCES[resource_type]()

    if _lastUpdated:
        raw = _lastUpdated
        op = "gt"
        for prefix in ("gt", "ge", "lt", "le", "eq"):
            if raw.startswith(prefix):
                op, raw = prefix, raw[len(prefix):]
                break
        try:
            cutoff = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            raise _outcome(400, "invalid",
                           f"_lastUpdated value '{_lastUpdated}' is not an ISO-8601 instant.") from None
        if cutoff.tzinfo is None:
            cutoff = cutoff.replace(tzinfo=timezone.utc)
        compare = {
            "gt": lambda d: d > cutoff, "ge": lambda d: d >= cutoff,
            "lt": lambda d: d < cutoff, "le": lambda d: d <= cutoff,
            "eq": lambda d: d == cutoff,
        }[op]
        items = [r for r in items
                 if compare(datetime.fromisoformat(r["meta"]["lastUpdated"].replace("Z", "+00:00")))]

    # Ordered by lastUpdated so a watermark scan is stable: paging over an
    # unordered set re-reads and skips rows as the watermark advances.
    items.sort(key=lambda r: (r["meta"]["lastUpdated"], r["id"]))
    total = len(items)
    page = items[_offset:_offset + _count]
    return JSONResponse(
        media_type="application/fhir+json",
        content=_bundle(resource_type, page, offset=_offset, count=_count,
                        total=total, params={"_lastUpdated": _lastUpdated}),
    )


@app.get("/fhir/R4/{resource_type}/{resource_id}")
def read(resource_type: str, resource_id: str,
         authorization: str | None = Header(None)) -> JSONResponse:
    _require_token(authorization)
    if resource_type not in RESOURCES:
        raise _outcome(404, "not-supported", f"Resource type '{resource_type}' is not supported.")
    for r in RESOURCES[resource_type]():
        if r["id"] == resource_id:
            return JSONResponse(media_type="application/fhir+json", content=_strip(r))
    raise _outcome(404, "not-found", f"{resource_type}/{resource_id} was not found.")


@app.post("/admin/touch")
def touch(resource_id: str = Query(..., description="the resource id to re-stamp"),
          authorization: str | None = Header(None)) -> dict:
    """Move one resource's ``lastUpdated`` to now.

    This is the demo's change generator. Pulse's watermark tier can then be shown
    detecting a real modification rather than a scripted one — the connector polls
    ``_lastUpdated gt <watermark>`` and the row appears because the server says
    it changed, not because a fixture said so.
    """
    _require_token(authorization)
    known = {r["id"] for fn in RESOURCES.values() for r in fn()}
    if resource_id not in known:
        raise _outcome(404, "not-found", f"No resource with id '{resource_id}'.")
    now = datetime.now(timezone.utc)
    _TOUCHED[resource_id] = now
    return {"touched": resource_id, "lastUpdated": _iso(now)}


if __name__ == "__main__":
    import uvicorn

    print(f"Fortis Clinical FHIR R4  →  http://127.0.0.1:{PORT}")
    print(f"  capability : http://127.0.0.1:{PORT}/fhir/R4/metadata")
    print(f"  token      : {API_TOKEN}")
    print()
    for name, fn in RESOURCES.items():
        print(f"  {name:14} {len(fn()):>3} resources")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
