"""
The embedding job — filling the vector index for concepts and passages.

Retrieval has had `LexicalSeeder`, `VectorSeeder` and `HybridSeeder` written and
selectable per lake since the beginning, and the vector table has been empty the
whole time. Every question answered so far was answered by keyword matching,
with the vector path code-complete and unfed. This is the job that feeds it.

**Four properties, each of which exists because its absence is a silent fault.**

*Nothing is written without its model's identity.* `model_id` is stored on every
row and the database CHECKs it. Two models do not share a vector space, so a
table holding vectors from both ranks nonsense confidently — and without
`model_id` there is no way to find which rows to rebuild after a swap.

*A batch is written whole or not at all.* A provider that returns nine vectors
for ten inputs leaves, if written positionally, nine correct rows and every row
after the gap attached to the wrong text. Retrieval then works, returns
plausible results, and is wrong with nothing to indicate it.

*Re-running costs nothing.* Work is selected by `embedding IS NULL`, so a second
run over an unchanged lake makes zero model calls. This is what makes Pulse
affordable: a folder rescan re-embeds only what actually changed.

*An unbound slot is a degradation, not an outage.* Retrieval still works and
still cites; a question phrased in different words from the concept simply will
not find it. The job says so and stops, rather than failing a compile.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sqlalchemy import text as sqltext

from ..model import client as model_client

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession

#: How many texts go to the provider in one call.
#:
#: Not a tuning knob so much as a blast radius: a failed batch is retried whole,
#: and a 2,000-item batch that fails on its last item costs 2,000 embeddings of
#: wasted spend. Small enough to lose cheaply, large enough that a 600k-passage
#: corpus is not 600k round trips.
BATCH = 128

#: The stored width. Matches `halfvec(1536)` on both tables. A model of a
#: different width is refused rather than truncated — see `model/client.embed`.
DIMENSIONS = 1536

SLOT = "index.embed"


@dataclass
class EmbedResult:
    embedded: int = 0
    skipped: int = 0
    """Rows that already carried a vector. The steady-state number."""
    failed: int = 0
    calls: int = 0
    error: str | None = None
    remediation: str | None = None
    model: str | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.error is None

    @property
    def summary(self) -> str:
        if self.error:
            return f"not run — {self.error}"
        if not self.embedded and not self.failed:
            return f"nothing to do ({self.skipped} already embedded)"
        return (f"{self.embedded} embedded in {self.calls} call(s)"
                + (f", {self.failed} failed" if self.failed else "")
                + f", {self.skipped} already had vectors")


# ---------------------------------------------------------------------------
def resolve_model(scoped: "TenantSession") -> dict | None:
    """The model bound to `index.embed`, or None.

    Resolution goes through the slot rather than a setting, so swapping the
    embedding model is an act with an approval and a ledger entry — the same as
    swapping the model that answers questions. It was previously the one model
    call in the platform that nothing governed.
    """
    row = scoped.session.execute(
        sqltext(
            """
            SELECT r.id, r.key, r.model_name, r.base_url, r.credential_ref, r.status
              FROM helix_task_slot_mappings m
              JOIN helix_model_registrations r
                ON r.org_id = m.org_id AND r.id = m.model_endpoint_id
             WHERE m.org_id = :org AND m.slot_key = :slot
             ORDER BY m.fallback_order
             LIMIT 1
            """
        ),
        {"org": scoped.org_id, "slot": SLOT},
    ).first()
    if row is None:
        return None
    return {
        "id": row.id, "key": row.key, "model_name": row.model_name,
        "base_url": row.base_url, "credential_ref": row.credential_ref,
        "status": row.status,
    }


def _api_key(scoped: "TenantSession", credential_ref: str | None) -> str | None:
    if not credential_ref:
        return None
    from ..connect import vault

    return (vault.get(scoped, credential_ref) or {}).get("api_key")


# ---------------------------------------------------------------------------
def run(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID | None = None,
    limit: int = 2000,
    include_concepts: bool = True,
    include_passages: bool = True,
) -> EmbedResult:
    """Embed everything in this lake that has no vector yet."""
    result = EmbedResult()

    reg = resolve_model(scoped)
    if reg is None:
        result.error = f"No model is bound to the {SLOT} slot."
        result.remediation = (
            "Bind one in Catalogue → Models. Until then retrieval is lexical-only: "
            "it still works and still cites, but a question phrased in different "
            "words from the concept will not find it."
        )
        return result
    if reg["status"] != "active":
        result.error = f"The model bound to {SLOT} is {reg['status']}, not active."
        result.remediation = "Re-test the registration in Catalogue → Models."
        return result

    result.model = reg["key"]
    api_key = _api_key(scoped, reg["credential_ref"])

    # ---- gather work --------------------------------------------------------
    #
    # `embedding IS NULL` is the whole work-selection rule, and it is why a
    # second run is free. The partial index ix_helix_passages_unembedded exists
    # precisely for this predicate.
    work: list[tuple[str, uuid.UUID, str]] = []

    if include_passages:
        rows = scoped.session.execute(
            sqltext(
                """
                SELECT id, text, section, heading_path
                  FROM helix_passages
                 WHERE org_id = :org AND embedding IS NULL
                   AND (CAST(:lake AS uuid) IS NULL OR lake_id = CAST(:lake AS uuid))
                 ORDER BY document_concept_id, ordinal
                 LIMIT :lim
                """
            ),
            {"org": scoped.org_id, "lake": lake_id, "lim": limit},
        ).all()
        for r in rows:
            # The heading path is prepended HERE, matching Passage.embedding_text().
            # It is the cheapest large win available: it puts "4.2 Exclusions"
            # inside the vector for a clause whose own words never say it.
            prefix = " › ".join(r.heading_path or [])
            work.append(("passage", r.id, f"{prefix}\n{r.text}" if prefix else r.text))

    if include_concepts:
        rows = scoped.session.execute(
            sqltext(
                """
                SELECT c.id, c.title, c.description, c.body_md
                  FROM helix_concepts c
                 WHERE c.org_id = :org
                   AND c.recorded_to IS NULL
                   AND c.lifecycle <> 'retired'
                   AND (CAST(:lake AS uuid) IS NULL OR c.lake_id = CAST(:lake AS uuid))
                   AND NOT EXISTS (
                       SELECT 1 FROM helix_concept_embeddings e
                        WHERE e.org_id = c.org_id AND e.concept_id = c.id
                          AND e.scope = 'node' AND e.recorded_to IS NULL
                   )
                 ORDER BY c.path
                 LIMIT :lim
                """
            ),
            {"org": scoped.org_id, "lake": lake_id, "lim": limit},
        ).all()
        for r in rows:
            # Title and description, not the whole body. A 400-page body averaged
            # into one vector means nothing; the body's detail is what passages
            # are for, and a concept's vector should represent the CONCEPT.
            text = " — ".join(x for x in (r.title, r.description) if x) or (r.body_md or "")[:2000]
            work.append(("concept", r.id, text))

    if not work:
        result.skipped = _already_embedded(scoped, lake_id)
        return result

    # ---- embed in batches ---------------------------------------------------
    for start in range(0, len(work), BATCH):
        chunk = work[start:start + BATCH]
        out = model_client.embed(
            base_url=reg["base_url"], api_key=api_key, model_name=reg["model_name"],
            inputs=[t for _, _, t in chunk], dimensions=DIMENSIONS,
        )
        result.calls += 1

        if not out.ok:
            # Stop, do not continue to the next batch. A provider failing at item
            # 300 usually keeps failing, and continuing turns one recoverable
            # error into a bill.
            result.failed += len(chunk)
            result.error = out.error
            result.remediation = out.remediation
            result.notes.append(
                f"stopped after {result.embedded} embedded; nothing partial was written"
            )
            return result

        for (kind, row_id, _), vector in zip(chunk, out.vectors, strict=True):
            literal = "[" + ",".join(f"{v:.6f}" for v in vector) + "]"
            if kind == "passage":
                scoped.session.execute(
                    sqltext(
                        """
                        UPDATE helix_passages
                           SET embedding = CAST(:vec AS halfvec),
                               embedding_model_id = :model,
                               embedded_at = now(),
                               updated_at = now()
                         WHERE org_id = :org AND id = :id
                        """
                    ),
                    {"vec": literal, "model": reg["key"], "org": scoped.org_id, "id": row_id},
                )
            else:
                scoped.session.execute(
                    sqltext(
                        """
                        INSERT INTO helix_concept_embeddings
                          (id, org_id, lake_id, concept_id, scope, embedding,
                           model_id, dim, content_hash, recorded_from, data_class)
                        VALUES
                          (:id, :org,
                           -- Read from the concept rather than taken from the
                           -- job argument: `run(lake_id=None)` embeds every
                           -- lake, and a job-level value would stamp them all
                           -- with NULL. The column is NOT NULL, so this failed
                           -- on the very first row the first time the job ever
                           -- ran -- which is also why it survived: the table had
                           -- zero rows and nothing had exercised the path.
                           (SELECT c.lake_id FROM helix_concepts c
                             WHERE c.org_id = :org AND c.id = :cid),
                           :cid, 'node', CAST(:vec AS halfvec), :model, :dim,
                           :hash, now(), 'content')
                        """
                    ),
                    {
                        "id": uuid.uuid4(), "org": scoped.org_id, "cid": row_id,
                        "vec": literal, "model": reg["key"], "dim": out.dimensions,
                        "hash": _hash_of(scoped, row_id),
                    },
                )
            result.embedded += 1

    result.skipped = _already_embedded(scoped, lake_id) - result.embedded
    return result


def _hash_of(scoped: "TenantSession", concept_id: uuid.UUID) -> str:
    """The concept's content hash, so a later edit can invalidate the vector."""
    return scoped.session.execute(
        sqltext("SELECT content_hash FROM helix_concepts WHERE org_id = :org AND id = :id"),
        {"org": scoped.org_id, "id": concept_id},
    ).scalar() or ""


def _already_embedded(scoped: "TenantSession", lake_id: uuid.UUID | None) -> int:
    return scoped.session.execute(
        sqltext(
            """
            SELECT (SELECT count(*) FROM helix_passages
                     WHERE org_id = :org AND embedding IS NOT NULL
                       AND (CAST(:lake AS uuid) IS NULL OR lake_id = CAST(:lake AS uuid)))
                 + (SELECT count(*) FROM helix_concept_embeddings
                     WHERE org_id = :org AND recorded_to IS NULL)
            """
        ),
        {"org": scoped.org_id, "lake": lake_id},
    ).scalar_one()


def query_embedder(scoped: "TenantSession"):
    """A callable that embeds one query string, or ``None`` if nothing is bound.

    This exists so the retrieval layer does not have to be handed an embedding
    function by every caller. It previously was: `get_seeder(..., embed_fn=...)`
    took one, **no caller anywhere supplied it**, and `VectorSeeder(None)`
    silently returned zero seeds. A lake configured for vector search got lexical
    results with nothing reporting the substitution.

    Where the embedder comes from is a platform decision — the `index.embed`
    slot — not something each call site should know.
    """
    reg = resolve_model(scoped)
    if reg is None or reg["status"] != "active":
        return None
    api_key = _api_key(scoped, reg["credential_ref"])

    def _embed(query: str) -> list[float] | None:
        out = model_client.embed(
            base_url=reg["base_url"], api_key=api_key, model_name=reg["model_name"],
            inputs=[query], dimensions=DIMENSIONS, timeout=20,
        )
        return out.vectors[0] if out.ok else None

    return _embed


def coverage(scoped: "TenantSession", lake_id: uuid.UUID | None = None) -> dict:
    """How much of this lake can be found by meaning rather than by keyword.

    Surfaced in the UI because an empty vector index is otherwise invisible, and
    it is the usual answer to "why can search not find a document that is
    plainly there?".
    """
    row = scoped.session.execute(
        sqltext(
            """
            SELECT count(*) AS total,
                   count(*) FILTER (WHERE embedding IS NOT NULL) AS embedded
              FROM helix_passages
             WHERE org_id = :org AND (CAST(:lake AS uuid) IS NULL OR lake_id = CAST(:lake AS uuid))
            """
        ),
        {"org": scoped.org_id, "lake": lake_id},
    ).first()
    return {
        "passages_total": row.total,
        "passages_embedded": row.embedded,
        "slot": SLOT,
        "bound": resolve_model(scoped) is not None,
    }
