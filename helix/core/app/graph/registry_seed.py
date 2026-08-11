"""The built-in type registry: 11 node types, 7 edge families, and the
constraints that make each type mean something.

**Types are a governed registry, not an enum.** Ontology sprawl — 200 types
where 30 would do — is the failure mode of every catalogue product ever sold,
so registering a *custom* type is an approved act with an impact preview. The
built-ins below are the seed a lake starts from.

The taxonomy that ends three-way overlap, stated once and referenced everywhere:

    a Skill **reasons** · a Decision Rule **evaluates** ·
    a Process **maps** · a consumption playbook **orders**
"""
from __future__ import annotations

from typing import Any

# --------------------------------------------------------------------------- #
#  Node types
# --------------------------------------------------------------------------- #
BUILTIN_NODE_TYPES: list[dict[str, Any]] = [
    {
        "key": "Entity",
        "label": "Entity",
        "description": "A thing the business has: Employee, Vendor, Invoice.",
        "required_frontmatter": ["type", "title"],
        "constraints": [
            {
                "key": "entity_is_grounded",
                "kind": "required_edge",
                "spec": {"edge": "grounded_in", "direction": "out", "min": 1},
                "message": "An Entity must be grounded_in at least one Source Table.",
                "severity": "error",
            }
        ],
    },
    {
        "key": "Metric",
        "label": "Metric",
        "description": "A number the business steers by, with a governed definition.",
        "required_frontmatter": ["type", "title", "description"],
        "constraints": [
            {
                "key": "metric_measures_an_entity",
                "kind": "required_edge",
                "spec": {"edge": "measures", "direction": "out", "min": 1},
                "message": "A Metric must measure at least one Entity.",
                "severity": "error",
            },
            {
                "key": "metric_is_grounded",
                "kind": "required_edge",
                "spec": {"edge": "grounded_in", "direction": "out", "min": 1},
                "message": "A Metric must be grounded_in at least one Source Table.",
                "severity": "error",
            },
        ],
    },
    {
        "key": "Business Rule",
        "label": "Business Rule",
        "description": (
            "A policy that constrains what an answer may say. Most are "
            "descriptive; the ones a business runs on daily become executable "
            "Decision Rules."
        ),
        "required_frontmatter": ["type", "title", "description"],
        "constraints": [
            {
                "key": "rule_has_an_owner",
                "kind": "required_frontmatter",
                "spec": {"fields": ["owner"]},
                "message": "A Business Rule must have a named owner.",
                "severity": "error",
            },
            {
                "key": "rule_has_a_citation",
                "kind": "required_edge",
                "spec": {"edge": "grounded_in", "direction": "out", "min": 1},
                "message": "A Business Rule must cite the document or statute it implements.",
                "severity": "error",
            },
        ],
    },
    {
        "key": "Glossary Term",
        "label": "Glossary Term",
        "description": "What a word means here, including what it does NOT mean.",
        "required_frontmatter": ["type", "title", "description"],
        "constraints": [],
    },
    {
        "key": "Document",
        "label": "Document",
        "description": "A policy, SOP or spreadsheet, with its version lineage.",
        "required_frontmatter": ["type", "title"],
        "constraints": [],
    },
    {
        "key": "Source Table",
        "label": "Source Table",
        "description": "A table or view in a connected system. Extracted, never authored.",
        "required_frontmatter": ["type", "title", "resource"],
        "constraints": [],
    },
    {
        "key": "Anti-Pattern",
        "label": "Anti-Pattern",
        "description": "Negative knowledge — what must never be done, and why.",
        "required_frontmatter": ["type", "title", "description"],
        "constraints": [],
    },
    {
        "key": "Process",
        "label": "Process",
        "description": "How work flows, step by step. A Process MAPS.",
        "required_frontmatter": ["type", "title"],
        "constraints": [],
    },
    {
        "key": "Skill",
        "label": "Skill",
        "description": (
            "Expertise as a first-class governed asset — the third circle of "
            "context (knowledge, EXPERTISE, norms) that no catalogue treats as "
            "first-class. Markdown carries when and why; the bound artifact "
            "carries the deterministic how, which preserves the no-LLM-math law. "
            "A Skill REASONS. Its SKILL.md export is its serialization."
        ),
        "required_frontmatter": ["type", "title", "capability_statement"],
        "constraints": [
            {
                "key": "skill_invokes_a_deterministic_artifact",
                "kind": "required_edge",
                "spec": {"edge": "invokes", "direction": "out", "min": 1},
                "message": (
                    "A Skill must invoke at least one deterministic artifact. "
                    "Reasoning with no bound artifact is an opinion."
                ),
                "severity": "error",
            },
            {
                "key": "skill_serves_a_persona",
                "kind": "required_edge",
                "spec": {"edge": "serves", "direction": "out", "min": 1},
                "message": "A Skill must serve at least one persona.",
                "severity": "error",
            },
        ],
    },
    {
        "key": "Attested Computation",
        "label": "Attested Computation",
        "description": (
            "Sanctioned computation as its own concept — OKF v0.2 §10. Its own "
            "concept rather than a field on a metric, because runtime decides "
            "what parameters mean, one computation backs many consumers, and "
            "trust state is per computation."
        ),
        "required_frontmatter": ["type", "title", "runtime"],
        "constraints": [
            {
                "key": "computation_declares_a_runtime",
                "kind": "required_frontmatter",
                "spec": {"fields": ["runtime"]},
                "message": (
                    "An Attested Computation must declare its runtime: "
                    "`parameters` is meaningless until you know what binds them."
                ),
                "severity": "error",
            }
        ],
    },
    {
        "key": "Few-Shot Example",
        "label": "Few-Shot Example",
        "description": (
            "A governed question/answer exemplar. `role` is either `exemplar` "
            "(may enter a prompt) or `gate` (a release test, NEVER entered into "
            "a prompt) — mixing them means the pass rate measures whether the "
            "model can copy an example it was handed, which is memorisation "
            "rather than capability."
        ),
        "required_frontmatter": ["type", "question", "expected", "intent", "role"],
        "constraints": [
            {
                "key": "example_exemplifies_something",
                "kind": "required_edge",
                "spec": {"edge": "exemplifies", "direction": "out", "min": 1},
                "message": (
                    "An example must exemplify at least one concept, so it is "
                    "reachable by attachment rather than by similarity alone."
                ),
                "severity": "error",
            }
        ],
    },
]


# --------------------------------------------------------------------------- #
#  Edge types — seven families
# --------------------------------------------------------------------------- #
def _edge(
    key: str,
    family: str,
    label: str,
    *,
    src: list[str] | None = None,
    tgt: list[str] | None = None,
    cardinality: str = "many_to_many",
    inferable: bool = False,
    propose_only: bool = False,
    description: str = "",
) -> dict[str, Any]:
    return {
        "key": key, "family": family, "label": label, "description": description,
        "allowed_source_types": src, "allowed_target_types": tgt,
        "cardinality": cardinality, "inferable": inferable,
        "propose_only": propose_only, "builtin": True,
    }


BUILTIN_EDGE_TYPES: list[dict[str, Any]] = [
    # --- grounding: lineage and citation precision -------------------------
    _edge("grounded_in", "grounding", "grounded in",
          tgt=["Source Table", "Document"],
          description="Where this meaning comes from. The citation path's first hop."),
    _edge("derived_from", "grounding", "derived from",
          description="Computed or extracted from another concept."),
    _edge("measures", "grounding", "measures",
          src=["Metric"], tgt=["Entity"],
          description="A Metric quantifies an Entity."),

    # --- structure: governed SQL planning and rollups -----------------------
    _edge("joins_via", "structure", "joins via",
          src=["Source Table"], tgt=["Source Table"],
          description="A source-local join the system itself declares — safe "
                      "because it is not an inference."),
    _edge("part_of", "structure", "part of",
          description="Hierarchy. Rollup consistency validates against it."),
    _edge("instance_of", "structure", "instance of"),

    # --- governance: compliance mapping and blast radius --------------------
    _edge("governs", "governance", "governs",
          src=["Business Rule"], tgt=["Metric", "Entity", "Process"],
          description="Direction is Rule -> Metric. The reverse is a different "
                      "assertion and is refused. Reaching a concept by this "
                      "edge puts the rule in the ALWAYS_INCLUDE block."),
    _edge("constrains", "governance", "constrains",
          src=["Business Rule", "Anti-Pattern"],
          description="Also mandatory-inbound for constraint completeness."),
    _edge("mitigates", "governance", "mitigates"),
    _edge("owned_by", "governance", "owned by", cardinality="many_to_one"),

    # --- time: version selection -------------------------------------------
    _edge("supersedes", "time", "supersedes", cardinality="one_to_one",
          description="The structural signal similarity search cannot see. A "
                      "supersedes edge appearing in a diff is the most "
                      "consequential change a proposal can carry."),

    # --- quality: contradiction, dedup, reconciliation ----------------------
    _edge("contradicts", "quality", "contradicts", inferable=True,
          description="Proposed when two active rules constrain the same entity "
                      "incompatibly — the rule that catches Basic-versus-Gross "
                      "before an employee disputes their settlement."),
    _edge("duplicates", "quality", "duplicates", inferable=True),
    _edge("exemplifies", "quality", "exemplifies",
          src=["Few-Shot Example"],
          description="How an example reaches the context: by ATTACHMENT, not "
                      "by similarity."),
    _edge("same_as", "quality", "same as",
          description="Identity, after a human confirms. Never auto-merged."),
    _edge("synonym_of", "quality", "synonym of",
          description="Glossary expansion walks this ONE hop. Expanding "
                      "transitively drifts the query."),
    _edge("maps_via", "quality", "maps via",
          description="Code and format reconciliation, including the "
                      "no-counterpart case."),

    # --- expertise: Skills attached to entities, metrics, personas ----------
    _edge("invokes", "expertise", "invokes",
          src=["Skill"],
          description="The deterministic artifact a Skill runs."),
    _edge("diagnoses", "expertise", "diagnoses",
          src=["Skill"], tgt=["Metric", "Entity"],
          description="Mandatory-outbound: diagnostic expertise is exactly the "
                      "low-similarity, high-impact content flat RAG discards."),
    _edge("applies_to", "expertise", "applies to", src=["Skill"]),
    _edge("serves", "expertise", "serves", src=["Skill"]),

    # --- consumption: reverse impact, out to the world ----------------------
    # Automatic and PROPOSE-ONLY. Mined from the query-history miner, the
    # Consumer Registry and Gateway citation logs -- behaviour-derived binding,
    # landing for steward confirmation, never hand-drawn.
    _edge("surfaced_by", "consumption", "surfaced by", propose_only=True,
          description="A BI dashboard, report or app reads this."),
    _edge("consumed_by", "consumption", "consumed by", propose_only=True,
          description="A registered agent or consumer reads this."),
    _edge("feeds", "consumption", "feeds", propose_only=True,
          description="A downstream Context Product depends on this."),
]


#: Certification expiry defaults: shorter for rules, longer for glossary terms.
#: A rule is the thing most likely to be quietly overtaken by a policy change.
CERTIFICATION_MONTHS = {
    "Business Rule": 6,
    "Attested Computation": 6,
    "Glossary Term": 24,
    "_default": 12,
}


def edge_family(edge_key: str) -> str | None:
    for e in BUILTIN_EDGE_TYPES:
        if e["key"] == edge_key:
            return e["family"]
    return None


def valid_targets_for(source_type: str, edge_key: str) -> list[str] | None:
    """What this edge may point at from this source type.

    Used to build the error message when an edge is refused: *"invalid edge
    type"* tells an author nothing about what they may write instead, which is
    the difference between a validation layer people learn and one they route
    around.
    """
    for e in BUILTIN_EDGE_TYPES:
        if e["key"] != edge_key:
            continue
        if e["allowed_source_types"] and source_type not in e["allowed_source_types"]:
            return []
        return e["allowed_target_types"]
    return None
