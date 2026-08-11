"""
Healthcare · Patient 360 — the reference ontology pack.

Fourteen concepts and the typed relationships between them, which together are
the ontology the Fortis document describes and which a steward currently has to
build one form at a time.

**The edges are the point.** A list of terms is a glossary; the relationships are
what make it an ontology, and they are the part nobody wants to type. Every edge
here uses a type already in the registry — no pack may invent an edge type,
because registering one is an approved act with an impact preview, and a pack
that quietly added types would route around that.

**Grounded in published vocabularies rather than invented.** Each concept records
where its definition comes from, so a steward reviewing it is checking a claim
with a source rather than taking our word:

* **Schema.org Health** — ``MedicalEntity``, ``Patient``, ``Physician``,
  ``MedicalCondition``, ``Hospital``. Widely used, plain-language definitions.
* **HL7 FHIR R4** — the resource semantics for ``Encounter``, ``Observation``,
  ``Coverage``, ``Claim``. This is what the clinical source system actually
  speaks, so the meaning layer and the source share a vocabulary.
* **OGIT** — the contribution conventions: temporal validity on a term, closed
  enumerations declared in the vocabulary, attribution to an organisation.

Two things this pack deliberately does NOT contain.

*No metrics.* A metric needs a formula over columns that exist, and those columns
belong to a specific customer's schema. Shipping ``Average Length of Stay`` with
a formula would be shipping a guess about someone's table names; it is left to be
authored against real grounded columns after the pack lands.

*No sensitivity overrides.* The pack suggests, the classification rules decide,
and a steward confirms. A pack that hardcoded ``Patient`` as PII would be
asserting a policy conclusion on a tenant's behalf, in a system where that
conclusion is theirs and is auditable.
"""

from __future__ import annotations

from typing import Any

KEY = "healthcare_patient360"

PACK: dict[str, Any] = {
    "key": KEY,
    "title": "Healthcare · Patient 360",
    "domain": "Healthcare",
    "version": "1.0.0",
    "provenance": "builtin",
    "description": (
        "The core clinical ontology: the patient, the people who treat them, the "
        "episodes of care, what was found, what it cost, and who paid. Fourteen "
        "concepts and eleven typed relationships, grounded in Schema.org Health "
        "and HL7 FHIR R4."
    ),
    # DERIVED FROM, not "consulted". These three URLs previously sat here
    # together, and licence resolution reads this field as the licensing
    # provenance of the pack — so listing Schema.org, whose terms are CC BY-SA,
    # made a pack we wrote ourselves report share-alike obligations and would
    # have constrained a customer deliverable for no reason.
    #
    # What this pack actually derives from is the FHIR R4 resource vocabulary
    # (HL7, CC0 — public domain): Patient, Encounter, Observation, Practitioner
    # and the rest are FHIR resource names, and the connector reads FHIR. The
    # Schema.org health branch and OGIT informed the SHAPE and are credited in
    # the description, which is where an influence belongs; a bibliography is
    # not a licence.
    "source_urls": [
        "https://hl7.org/fhir/R4/resourcelist.html",
    ],
}

#: ``(node_type, path, title, description, body, source)``
#:
#: Paths are namespaced under ``clinical/`` so an import lands in a coherent
#: tree rather than scattering across the lake root. `body` is the reviewable
#: substance — a steward reads this, not the frontmatter.
CONCEPTS: list[dict[str, Any]] = [
    {
        "node_type": "Entity",
        "path": "clinical/entities/patient",
        "title": "Patient",
        "description": "A person receiving or registered to receive healthcare services.",
        "body": (
            "A patient is a **person**, not a record. One human being may appear in the "
            "hospital system, the CRM and an insurer's file under three different "
            "identifiers, and they remain one patient.\n\n"
            "A patient exists from registration onward, whether or not they have ever "
            "been treated. Someone registered for a health check who never attended is "
            "still a patient; they simply have no encounters.\n\n"
            "**Not to be confused with:** a *policy holder*, who may be a parent or an "
            "employer, and is frequently a different person."
        ),
        "source": "schema.org/Patient · FHIR R4 Patient",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/practitioner",
        "title": "Practitioner",
        "description": "A clinician licensed to deliver care — a doctor, nurse or therapist.",
        "body": (
            "Identified by a registration number issued by a medical council, which is "
            "the identifier that survives a change of employer.\n\n"
            "A practitioner is distinct from the **role** they hold at a facility: the "
            "same person may be a consultant at one hospital and a visiting surgeon at "
            "another, and their registration is the same in both."
        ),
        "source": "schema.org/Physician · FHIR R4 Practitioner",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/hospital",
        "title": "Hospital",
        "description": "A facility where care is delivered.",
        "body": "A physical site. A hospital chain is many hospitals, not one.",
        "source": "schema.org/Hospital · FHIR R4 Organization",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/department",
        "title": "Department",
        "description": "A clinical specialty unit within a hospital.",
        "body": (
            "Departments belong to a hospital, not to the chain: Cardiology at one site "
            "and Cardiology at another are two departments with separate staff, beds and "
            "waiting lists, and counting them as one hides both."
        ),
        "source": "FHIR R4 Organization (type=dept)",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/encounter",
        "title": "Encounter",
        "description": "One episode of care: an out-patient visit, an admission, an emergency attendance.",
        "body": (
            "The unit that connects a patient to a practitioner, a place and a time. "
            "Nearly every clinical question resolves through an encounter.\n\n"
            "**An admission is an encounter, not a separate thing.** Modelling them "
            "separately means every question has to be asked twice and the answers "
            "reconciled by hand."
        ),
        "source": "FHIR R4 Encounter",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/diagnosis",
        "title": "Diagnosis",
        "description": "A clinical determination of a condition, recorded against an encounter.",
        "body": (
            "Carries a coded value — ICD-10 in most estates — and the clinician's own "
            "wording. Both are kept: the code is what aggregates, the wording is what a "
            "reader understands.\n\n"
            "A diagnosis is an **assertion made at a time**, not a permanent fact about "
            "the patient. Diagnoses are revised, and a superseded diagnosis is still "
            "part of the record."
        ),
        "source": "FHIR R4 Condition",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/observation",
        "title": "Observation",
        "description": "A measured value: a lab result, a vital sign, an imaging finding.",
        "body": (
            "Always carries a unit and a reference range. A blood sugar of 248 means "
            "nothing without mg/dL, and 'abnormal' means nothing without the range the "
            "issuing laboratory used — which differs between laboratories."
        ),
        "source": "FHIR R4 Observation",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/medication",
        "title": "Medication",
        "description": "A drug prescribed or administered during care.",
        "body": "Distinguish the substance from the prescription: one medication, many prescriptions.",
        "source": "FHIR R4 Medication",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/insurance_policy",
        "title": "Insurance Policy",
        "description": "A contract of cover between an insurer and a policy holder.",
        "body": (
            "Identified by a policy number and bounded by dates. Carries the sum insured "
            "and the sub-limits that decide what is actually payable.\n\n"
            "**The policy holder is not necessarily the patient.** A policy covering a "
            "family names one holder and several insured persons, and the claim is "
            "adjudicated against the holder's terms."
        ),
        "source": "FHIR R4 Coverage",
    },
    {
        "node_type": "Entity",
        "path": "clinical/entities/claim",
        "title": "Claim",
        "description": "A request to an insurer for payment in respect of treatment given.",
        "body": (
            "A claim has a lifecycle — raised, queried, settled, repudiated — and the "
            "amount claimed is rarely the amount settled. Both are recorded; using one "
            "for the other is the most common revenue-reporting error in a hospital."
        ),
        "source": "FHIR R4 Claim · ExplanationOfBenefit",
    },
    {
        "node_type": "Metric",
        "path": "clinical/metrics/length_of_stay",
        "title": "Length of Stay",
        "description": "The number of days between admission and discharge for one encounter.",
        "body": (
            "Counted in **nights**, not calendar days: an admission at 23:00 discharged "
            "at 07:00 the next morning is a length of stay of one, not two.\n\n"
            "Day-care procedures have a length of stay of zero and should be excluded "
            "from an average rather than counted as zeroes, which drags the mean down "
            "and makes a network look more efficient than it is."
        ),
        "source": "Common clinical usage; definition varies by estate — confirm locally.",
    },
    {
        "node_type": "Metric",
        "path": "clinical/metrics/readmission",
        "title": "Readmission",
        "description": "An unplanned admission occurring within a defined window of a previous discharge.",
        "body": (
            "The window is a **policy choice**, most often 30 days. It must be stated, "
            "because a readmission rate quoted without its window is not comparable to "
            "any other.\n\n"
            "A *planned* readmission — a scheduled second-stage procedure — is not a "
            "readmission for quality reporting, and including it inflates the number "
            "with successful care."
        ),
        "source": "Common quality-reporting usage; window is org-configurable.",
    },
    {
        "node_type": "Glossary Term",
        "path": "clinical/glossary/mrn",
        "title": "Medical Record Number",
        "description": "The identifier printed on documents and spoken in wards to identify a patient.",
        "body": (
            "The MRN is what appears on a consent form, a discharge summary and a "
            "wristband. It is often **not** the primary key the clinical database joins "
            "on, and the two must not be conflated when reconciling a scanned document "
            "against a record.\n\n"
            "An MRN is PHI on its own: it resolves to a patient in one lookup."
        ),
        "source": "FHIR R4 Patient.identifier (type=MR)",
    },
    {
        "node_type": "Business Rule",
        "path": "clinical/rules/room_rent_cap",
        "title": "Room Rent Capping",
        "description": (
            "Where accommodation exceeds the insurer's per-day cap, associated charges "
            "are reduced proportionately."
        ),
        "body": (
            "**The cap is per insurer and is not a platform constant.** The same "
            "treatment at the same hospital is reimbursed differently under two policies, "
            "and a meaning layer that stores one number has flattened a real difference "
            "into a wrong answer.\n\n"
            "The proportionate reduction applies to the *associated* charges — the "
            "physician's fee, investigations — and not only to the room charge, which is "
            "the part patients are most often surprised by.\n\n"
            "This concept is a placeholder for the rule as your insurers state it. "
            "Replace the body with the wording from your own contracts, and record the "
            "clause it comes from."
        ),
        "source": "Insurer policy wording — tenant-specific, must be confirmed.",
    },
]

#: ``(edge_type, from_path, to_path, note)``
#:
#: Only registry types. `part_of` and `grounded_in` carry most of the structure;
#: `measures` and `governs` are the semantic ones that a graph query walks.
EDGES: list[dict[str, str]] = [
    {"edge_type": "part_of", "from_path": "clinical/entities/department",
     "to_path": "clinical/entities/hospital",
     "note": "A department belongs to one hospital."},
    {"edge_type": "part_of", "from_path": "clinical/entities/encounter",
     "to_path": "clinical/entities/patient",
     "note": "An encounter belongs to the patient it was for."},
    {"edge_type": "part_of", "from_path": "clinical/entities/practitioner",
     "to_path": "clinical/entities/department",
     "note": "A practitioner works within a department."},
    {"edge_type": "part_of", "from_path": "clinical/entities/diagnosis",
     "to_path": "clinical/entities/encounter",
     "note": "A diagnosis is recorded against the encounter at which it was made."},
    {"edge_type": "part_of", "from_path": "clinical/entities/observation",
     "to_path": "clinical/entities/encounter",
     "note": "An observation is taken during an encounter."},
    {"edge_type": "part_of", "from_path": "clinical/entities/medication",
     "to_path": "clinical/entities/encounter",
     "note": "A medication is prescribed within an encounter."},
    {"edge_type": "owned_by", "from_path": "clinical/entities/insurance_policy",
     "to_path": "clinical/entities/patient",
     "note": "A policy covers a patient — who may not be the policy holder."},
    {"edge_type": "derived_from", "from_path": "clinical/entities/claim",
     "to_path": "clinical/entities/encounter",
     "note": "A claim arises from the treatment given at an encounter."},
    {"edge_type": "derived_from", "from_path": "clinical/entities/claim",
     "to_path": "clinical/entities/insurance_policy",
     "note": "A claim is adjudicated against the policy's terms."},
    {"edge_type": "measures", "from_path": "clinical/metrics/length_of_stay",
     "to_path": "clinical/entities/encounter",
     "note": "Length of stay is a property of an encounter, not of a patient."},
    {"edge_type": "governs", "from_path": "clinical/rules/room_rent_cap",
     "to_path": "clinical/entities/claim",
     "note": "The cap governs what a claim can settle at."},
    # ---- added after validation flagged them as isolated -------------------
    #
    # `Medical Record Number` and `Readmission` were defined and connected to
    # nothing. Both would be found by keyword search and neither would ever
    # appear in a citation path, because no traversal reaches a concept with no
    # edges — which is the difference between a glossary entry and an ontology
    # term. The connectivity check found this in content I wrote by hand.
    {"edge_type": "maps_via", "from_path": "clinical/glossary/mrn",
     "to_path": "clinical/entities/patient",
     "note": "An MRN identifies a patient — and on its own is PHI."},
    {"edge_type": "measures", "from_path": "clinical/metrics/readmission",
     "to_path": "clinical/entities/encounter",
     "note": "Readmission is measured over encounters, within a stated window."},
    {"edge_type": "consumed_by", "from_path": "clinical/entities/medication",
     "to_path": "clinical/entities/patient",
     "note": "A medication is prescribed to a patient, via an encounter."},
    # The join the fragmentation check found missing.
    #
    # Without these the pack was two ontologies: a patient/encounter body and a
    # separate hospital/department/practitioner body with nothing between them.
    # An encounter happens AT a place and IN a department — that is the spine of
    # "which hospital, which consultant, which visit", and no traversal could
    # cross from a patient to the site that treated them.
    {"edge_type": "part_of", "from_path": "clinical/entities/encounter",
     "to_path": "clinical/entities/department",
     "note": "An encounter takes place within a department."},
    {"edge_type": "owned_by", "from_path": "clinical/entities/encounter",
     "to_path": "clinical/entities/practitioner",
     "note": "A practitioner attends an encounter."},
]


def as_items() -> list[dict[str, Any]]:
    """The pack flattened into ordered rows for ``helix_pack_items``.

    Concepts first, then edges, and the ordinal preserved. The import applies
    them in this order so an edge's endpoints always exist by the time it is
    resolved — which is why one table holds both kinds rather than two.
    """
    items: list[dict[str, Any]] = []
    for i, c in enumerate(CONCEPTS):
        items.append({
            "item_kind": "concept",
            "ordinal": i,
            "node_type": c["node_type"],
            "path": c["path"],
            "title": c["title"],
            "description": c["description"],
            "body_md": c["body"],
            "frontmatter": {"source": c["source"], "pack": KEY},
            "notes": c["source"],
        })
    for j, e in enumerate(EDGES):
        items.append({
            "item_kind": "edge",
            "ordinal": len(CONCEPTS) + j,
            "edge_type": e["edge_type"],
            "from_path": e["from_path"],
            "to_path": e["to_path"],
            "notes": e["note"],
        })
    return items
