"""
Induction — proposing meaning from what was actually connected.

The Ontology Hub answers *"where do I start?"* with published vocabularies. This
answers the harder question: *"what does MY data mean?"* — and it must, because a
catalogue of borrowed packs is not an ontology of the customer's business.

**Two sources, both propose-only.**

*From discovered schemas.* A table named `patients` with `mrn`, `date_of_birth`
and `email` is evidence about a domain. Matched against an adopted pack by
embedding similarity, it proposes *"your `patients` table looks like the pack's
`Patient` concept"* with a similarity a steward can weigh.

*From passages.* A policy PDF that defines a term is the only place that
definition exists. Ontology-guided extraction proposes the concept **with
`grounded_in` edges to the passages that justified it**, so the steward reads
the source sentence next to the proposal rather than trusting a summary.

Three rules this module holds.

**Guided, never open-ended.** Extraction is asked *"which of these concepts does
this passage define?"*, never *"what concepts are in this text?"* An unguided
extractor invents a private vocabulary per document, and a graph of one-off
concepts is worse than no graph — it looks populated.

**Every proposal cites.** A concept proposed from a passage carries the passage
id, its page and its heading path. A proposal a steward cannot check is one they
will approve unread, which is the failure mode that discredits the whole idea.

**Nothing is written.** Output is queue items. The steward writes.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable

from sqlalchemy import text as sqltext

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession

#: Below this cosine similarity a schema-to-concept match is noise. Chosen so
#: `patients`→`Patient` clears it and `tariffs`→`Patient` does not; a floor low
#: enough to catch everything produces a queue nobody reads.
MATCH_FLOOR = 0.42

class ModelUnavailable(RuntimeError):
    """The induction model did not answer.

    Raised rather than returning an empty list, because "the model was
    unreachable" and "this document defines none of these concepts" are opposite
    findings that a caller must be able to tell apart. Returning `[]` for both
    is how an outage gets recorded as a clean review.
    """


#: A passage shorter than this rarely defines anything — it is a heading, a page
#: number, or a fragment. Sending it to a model is spend with no yield.
MIN_PASSAGE_CHARS = 120


@dataclass
class Proposal:
    """One proposed concept or link, with what justifies it."""

    kind: str                      # "schema_match" | "passage_definition"
    target_path: str               # the pack/lake concept this concerns
    target_title: str
    source_ref: str                # table name, or passage id
    confidence: float
    rationale: str
    evidence: dict[str, Any] = field(default_factory=dict)
    #: Set only for passage proposals: the passages that justified it, each with
    #: page and heading path so a steward can open the document at the right
    #: place instead of searching it.
    citations: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind, "target_path": self.target_path,
            "target_title": self.target_title, "source_ref": self.source_ref,
            "confidence": round(self.confidence, 3), "rationale": self.rationale,
            "evidence": self.evidence, "citations": self.citations,
        }


# ---------------------------------------------------------------------------
#  1 · From discovered schemas — no model required
# ---------------------------------------------------------------------------
def from_schemas(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID,
    limit: int = 50,
) -> list[Proposal]:
    """Match extracted source tables against the lake's own concepts.

    Uses the embeddings that already exist, so this costs **zero model calls**:
    the concepts were embedded when they were written, and a source table's
    concept was embedded the same way. Similarity between two stored vectors is
    a database operation.

    Matches source-grounded concepts against authored ones only. A source table
    matching another source table is not induction — that is the reconciler's
    job, and mixing the two would raise the same pair on two queues.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            WITH src AS (
                SELECT c.id, c.title, c.path, c.namespace,
                       c.frontmatter->>'resource' AS resource, e.embedding
                  FROM helix_concepts c
                  JOIN helix_concept_embeddings e
                    ON e.concept_id = c.id AND e.org_id = c.org_id
                 WHERE c.org_id = :org AND c.lake_id = :lake
                   AND c.recorded_to IS NULL
                   -- Extracted FROM a source table. `resource` is what EXTRACT
                   -- writes and nothing else does, which makes it the honest
                   -- discriminator: an adopted pack concept also carries a
                   -- namespace (its pack key), so filtering on namespace alone
                   -- put every target on the source side and matched nothing.
                   AND c.frontmatter->>'resource' IS NOT NULL
            ),
            tgt AS (
                SELECT c.id, c.title, c.path, nt.key AS node_type, c.description,
                       e.embedding
                  FROM helix_concepts c
                  JOIN helix_concept_embeddings e
                    ON e.concept_id = c.id AND e.org_id = c.org_id
                  JOIN helix_node_type_registry nt
                    ON nt.id = c.node_type_id AND nt.org_id = c.org_id
                 WHERE c.org_id = :org AND c.lake_id = :lake
                   AND c.recorded_to IS NULL
                   -- Meaning that was authored or adopted, never read off a
                   -- table. This is what the source is being matched against.
                   AND c.frontmatter->>'resource' IS NULL
            )
            SELECT src.title AS src_title, src.resource, src.namespace,
                   tgt.title AS tgt_title, tgt.path AS tgt_path,
                   tgt.node_type, tgt.description,
                   1 - (src.embedding <=> tgt.embedding) AS similarity
              FROM src CROSS JOIN tgt
             WHERE 1 - (src.embedding <=> tgt.embedding) >= :floor
             ORDER BY similarity DESC
             LIMIT :lim
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "floor": MATCH_FLOOR, "lim": limit},
    ).all()

    return [
        Proposal(
            kind="schema_match",
            target_path=r.tgt_path, target_title=r.tgt_title,
            source_ref=r.resource or f"{r.namespace}.{r.src_title}",
            confidence=float(r.similarity),
            rationale=(
                f"The source table {r.src_title!r} resembles the concept "
                f"{r.tgt_title!r} ({r.node_type}). Proposing a grounding link so "
                f"the concept can be answered from live data rather than from "
                f"documents alone."
            ),
            evidence={"similarity": round(float(r.similarity), 3),
                      "namespace": r.namespace, "node_type": r.node_type,
                      "measured_by": "cosine distance between stored embeddings"},
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
#  2 · From passages — guided extraction, one small model call per batch
# ---------------------------------------------------------------------------
_PROMPT = """You are matching passages from a document against a FIXED list of concepts.

CONCEPTS (you may ONLY use these exact paths):
{concepts}

PASSAGES:
{passages}

For each passage that DEFINES, CONSTRAINS or gives a rule about one of the
concepts above, output one row. Ignore passages that merely mention a concept in
passing — a definition states what something IS or what governs it.

Return ONLY a JSON array, no prose:
[{{"passage": <passage number>, "path": "<exact concept path from the list>",
   "confidence": <0.0-1.0>, "why": "<max 15 words>"}}]

Return [] if no passage defines any listed concept. Do not invent paths."""


def from_passages(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID,
    complete: Callable[[str], str],
    max_passages: int = 12,
    max_concepts: int = 40,
) -> list[Proposal]:
    """Ask which passages define which of the lake's concepts.

    ``complete`` is injected — the module never resolves a model slot itself, so
    it is testable without a key and cannot make an ungoverned call.

    **Guided.** The model chooses from a supplied list of paths and is told not
    to invent. A path it returns that is not on the list is dropped and counted,
    because an extractor that invents concepts produces a private vocabulary per
    document and a graph that looks populated while being useless.

    Batched into ONE call. Per-passage calls cost N times as much and buy
    nothing: the model sees more context in a batch, not less.
    """
    concepts = scoped.session.execute(
        sqltext(
            """
            SELECT c.path, c.title, nt.key AS node_type, left(c.description, 110) AS blurb
              FROM helix_concepts c
              JOIN helix_node_type_registry nt
                ON nt.id = c.node_type_id AND nt.org_id = c.org_id
             WHERE c.org_id = :org AND c.lake_id = :lake AND c.recorded_to IS NULL
               AND nt.key IN ('Entity','Business Rule','Glossary Term','Metric','Process')
             ORDER BY c.path
             LIMIT :lim
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "lim": max_concepts},
    ).all()
    if not concepts:
        return []

    passages = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.text, p.page_from, p.page_to, p.heading_path, p.kind
              FROM helix_passages p
             WHERE p.org_id = :org AND p.lake_id = :lake
               AND length(p.text) >= :minlen
             ORDER BY p.ordinal
             LIMIT :lim
            """
        ),
        {"org": scoped.org_id, "lake": lake_id,
         "minlen": MIN_PASSAGE_CHARS, "lim": max_passages},
    ).all()
    if not passages:
        return []

    valid = {c.path: c for c in concepts}
    prompt = _PROMPT.format(
        concepts="\n".join(
            f"- {c.path} | {c.title} ({c.node_type}) | {c.blurb or ''}" for c in concepts),
        # Truncated per passage. A definition is near the start of a passage; the
        # tail is examples, and paying for it on every call is waste.
        passages="\n\n".join(
            f"[{i}] (p.{p.page_from}, {p.heading_path or 'no heading'})\n"
            f"{' '.join(p.text.split())[:420]}"
            for i, p in enumerate(passages)),
    )

    raw = complete(prompt)
    rows = _parse_rows(raw)

    out: list[Proposal] = []
    for row in rows:
        path = str(row.get("path", ""))
        if path not in valid:
            # Dropped, not coerced. A near-miss path is the model inventing, and
            # fuzzy-matching it back onto a real concept would launder the
            # invention into a citation.
            continue
        try:
            idx = int(row.get("passage", -1))
        except (TypeError, ValueError):
            continue
        if not 0 <= idx < len(passages):
            continue

        p = passages[idx]
        target = valid[path]
        out.append(Proposal(
            kind="passage_definition",
            target_path=path, target_title=target.title,
            source_ref=str(p.id),
            confidence=_clamp(row.get("confidence")),
            rationale=str(row.get("why", ""))[:160],
            evidence={"passage_kind": p.kind, "extracted_by": "guided"},
            citations=[{
                "passage_id": str(p.id),
                "page_from": p.page_from, "page_to": p.page_to,
                "heading_path": p.heading_path,
                # The sentence itself, so the steward reads the source rather
                # than the model's paraphrase of it.
                "quote": " ".join(p.text.split())[:300],
            }],
        ))
    return out


# ---------------------------------------------------------------------------
#  Resolving the model — through the slot, never from a setting
# ---------------------------------------------------------------------------
SLOT = "graph.induct"


def completer(
    scoped: "TenantSession",
    slot: str = SLOT,
    *,
    fallback: str = "[]",
) -> Callable[[str], str] | None:
    """A callable that completes one prompt, or ``None`` if nothing is bound.

    `slot` is a parameter rather than a constant because every model call in the
    product resolves the same way — through the allowlist, the ledger and the
    swap-without-deploy machinery — and a second copy of this function for a
    second slot would be a second place for that governance to drift.

    Resolved through the task slot so an induction run is governed by the same
    allowlist, ledger and swap-without-deploy machinery as every other model
    call. Returning ``None`` rather than raising is deliberate: with no model
    bound, schema induction still works and costs nothing, and a caller should
    degrade to it rather than fail.
    """
    from ..connect import vault
    from ..model import client as model_client

    row = scoped.session.execute(
        sqltext(
            """
            SELECT r.model_name, r.base_url, r.credential_ref, r.status
              FROM helix_task_slot_mappings m
              JOIN helix_model_registrations r
                ON r.org_id = m.org_id AND r.id = m.model_endpoint_id
             WHERE m.org_id = :org AND m.slot_key = :slot
             ORDER BY m.fallback_order
             LIMIT 1
            """
        ),
        {"org": scoped.org_id, "slot": slot},
    ).first()
    if row is None or row.status != "active":
        return None

    api_key = (vault.get(scoped, row.credential_ref) or {}).get("api_key")

    def _complete(prompt: str) -> str:
        out = model_client.complete(
            base_url=row.base_url, api_key=api_key, model_name=row.model_name,
            prompt=prompt,
            # `fallback` is required by the client: every completion must say
            # what it degrades TO, so a model outage produces a stated absence
            # rather than a silent empty string somewhere downstream.
            fallback=fallback,
            # A classification result is a short JSON array. Capping this is the
            # difference between a few hundred output tokens and a few thousand
            # if the model decides to explain itself.
            max_tokens=700, temperature=0.0, timeout=60,
        )
        # `Completion` reports degradation through `fallback_reason`, not
        # through an `ok` flag. Testing for `ok` with a default of False threw
        # away every SUCCESSFUL response and returned the empty-array fallback
        # — indistinguishable, downstream, from a document that defines nothing.
        if out.fallback_reason:
            raise ModelUnavailable(
                f"The induction model degraded: {out.fallback_reason}. No "
                f"proposals were produced, and this is NOT the same as finding "
                f"nothing to propose."
            )
        return out.text or ""

    return _complete


def _clamp(v: Any) -> float:
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return 0.5


def _parse_rows(raw: str) -> list[dict]:
    """Pull the JSON array out of whatever the model returned.

    Models wrap JSON in prose and fences however clearly they are told not to,
    and a parse failure here would silently mean "no proposals" — which reads
    as a clean document rather than as a broken parser.
    """
    if not raw:
        return []
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        parsed = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []
    return [r for r in parsed if isinstance(r, dict)]


# ---------------------------------------------------------------------------
#  Persistence — into the EXISTING queue, as the existing producer kind
# ---------------------------------------------------------------------------
#: `ai_authored_verify` is already one of the queue's producer kinds and means
#: exactly this: a machine drafted something and a human must verify it. Adding
#: an `induction` kind would need a migration and would give induction its own
#: inbox — and a second inbox is how a review queue loses its audience.
QUEUE_KIND = "ai_authored_verify"


def enqueue(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID,
    proposals: list[Proposal],
    product_id: uuid.UUID | None = None,
) -> dict[str, int]:
    """Put proposals in the review queue. **Writes no concepts and no edges.**

    Deduped by `(lake, kind, target, source)`. Re-running induction on an
    unchanged corpus must not multiply the queue — re-enqueueing an open item
    bumps its confidence and evidence instead, which is the behaviour the queue
    contract already specifies for every other producer.
    """
    written = 0
    bumped = 0
    for p in proposals:
        dedupe = f"induct:{lake_id}:{p.kind}:{p.target_path}:{p.source_ref}"
        existing = scoped.session.execute(
            sqltext(
                """
                SELECT id FROM helix_review_queue_items
                 WHERE org_id = :org AND dedupe_key = :dk
                   AND state IN ('open', 'claimed')
                """
            ),
            {"org": scoped.org_id, "dk": dedupe},
        ).scalar()

        evidence = {**p.evidence, "citations": p.citations,
                    "target_path": p.target_path, "source_ref": p.source_ref,
                    "rationale": p.rationale}

        if existing:
            scoped.session.execute(
                sqltext(
                    """
                    UPDATE helix_review_queue_items
                       SET confidence = GREATEST(confidence, :conf),
                           evidence_refs = CAST(:ev AS jsonb),
                           updated_at = now()
                     WHERE org_id = :org AND id = :id
                    """
                ),
                {"conf": p.confidence, "ev": json.dumps(evidence, default=str),
                 "org": scoped.org_id, "id": existing},
            )
            bumped += 1
            continue

        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_review_queue_items
                    (id, org_id, lake_id, product_id, kind, dedupe_key,
                     subject_kind, title, summary, origin_signal, channel,
                     evidence_refs, confidence, state, data_class)
                VALUES (:id, :org, :lake, :pid, :kind, :dk,
                        'concept', :title, :summary, :origin, 'induction',
                        CAST(:ev AS jsonb), :conf, 'open', 'operational_metadata')
                """
            ),
            {
                "id": uuid.uuid4(), "org": scoped.org_id, "lake": lake_id,
                "pid": product_id, "kind": QUEUE_KIND, "dk": dedupe,
                "title": (f"Ground {p.target_title!r} in {p.source_ref.split(':')[-1]}"
                          if p.kind == "schema_match"
                          else f"{p.target_title!r} is defined in a document"),
                "summary": p.rationale,
                "origin": p.kind,
                "ev": json.dumps(evidence, default=str),
                "conf": p.confidence,
            },
        )
        written += 1

    return {"queued": written, "updated": bumped, "concepts_written": 0}
