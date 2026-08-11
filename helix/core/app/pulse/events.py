"""Context Pulse — change capture and incremental derivation.

Most "AI knowledge bases" rot the moment they are built. Pulse is what stops
that, and the whole design reduces to one sentence:

> **Data flows; meaning waits for a human.**

A salary row changes at 09:14 and by 09:16 the watermarks, counts and freshness
badge are current — nobody was asked anything, because nothing *meant* anything
new. At 11:02 IT adds a column and that opens a review task, because a new
column is new meaning and applying it unreviewed is how a lake silently starts
answering differently.

Capture is a **ladder**, not a mechanism, and every connection sits visibly on
the highest rung its source and its owner allow. The three tricks below are the
entire industry's answer to *"how do you find out what changed?"* — push,
ask-since, and compare — and all three converge on the same normalized envelope,
after which Pulse neither knows nor cares where a change came from.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Sequence

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession

#: Kinds a schema change can take. `schema_change` is the one that gates.
DATA_LEVEL = {"row_change"}
MEANING_LEVEL = {"schema_change", "doc_added", "doc_modified", "doc_removed"}


@dataclass
class ChangeEvent:
    """The one envelope every tier emits.

    ``payload_ref`` is a **pointer to staged detail, never inline bulk data**:
    an event carrying a megabyte of rows turns the queue into a data store and
    the first replay into an outage.
    """

    connection_id: uuid.UUID
    kind: str
    entity: str
    op: str | None = None
    cursor: str | None = None
    observed_at: datetime | None = None
    payload_ref: str | None = None
    capture_tier: str | None = None
    lake_id: uuid.UUID | None = None
    detail: dict[str, Any] = field(default_factory=dict)

    def idempotency_key(self) -> str:
        """Dedupe on redelivery.

        Every tier delivers at least once, and at-least-once delivery without
        an idempotency key is at-least-once *derivation* — which double-counts
        and is very hard to notice, because the numbers stay plausible.
        """
        # `detail` is part of the key, and has to be.
        #
        # A snapshot-diff tier carries no cursor and no observed_at, so without
        # it every structural change to one table hashed identically: a column
        # added today and a DIFFERENT column added next month produced the same
        # key, and the second was dropped as a duplicate forever. Dedupe is
        # meant to absorb REDELIVERY of one change, not to collapse distinct
        # ones — and the failure was silent, which is the worst property a
        # dropped governance event can have.
        #
        # Sorted keys so the same change always hashes the same way; an empty
        # detail contributes nothing, so every other tier's keys are unchanged.
        material = "|".join(
            [str(self.connection_id), self.kind, self.entity, self.op or "",
             self.cursor or "", (self.observed_at or datetime.min).isoformat(),
             json.dumps(self.detail, sort_keys=True, default=str) if self.detail else ""]
        )
        return hashlib.sha256(material.encode()).hexdigest()[:40]

    @property
    def is_meaning_level(self) -> bool:
        return self.kind in MEANING_LEVEL


def emit(scoped: TenantSession, events: Sequence[ChangeEvent]) -> int:
    """Land events on the durable queue. Duplicates are dropped silently.

    Silently is correct here: a redelivered event is the transport working as
    designed, not an error worth surfacing.
    """
    written = 0
    for e in events:
        result = scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_change_events
                  (id, org_id, connection_id, lake_id, kind, entity, op, cursor,
                   observed_at, captured_at, payload_ref, idempotency_key,
                   capture_tier, data_class)
                VALUES (:id, :org, :conn, :lake, :kind, :entity, :op, :cursor,
                        :observed, now(), :ref, :idem, :tier, 'operational_metadata')
                ON CONFLICT (org_id, connection_id, idempotency_key) DO NOTHING
                """
            ),
            {
                "id": uuid.uuid4(), "org": scoped.org_id, "conn": e.connection_id,
                "lake": e.lake_id, "kind": e.kind, "entity": e.entity, "op": e.op,
                "cursor": e.cursor, "observed": e.observed_at, "ref": e.payload_ref,
                "idem": e.idempotency_key(), "tier": e.capture_tier,
            },
        )
        written += result.rowcount or 0
    return written


# --------------------------------------------------------------------------- #
#  The three tricks — T4 poll, T5 snapshot diff, T2 trigger drain
# --------------------------------------------------------------------------- #
def poll_watermark(
    scoped: TenantSession,
    *,
    connection_id: uuid.UUID,
    connector,
    config: dict[str, Any],
    entity: str,
    cursor_column: str,
    lake_id: uuid.UUID | None = None,
) -> list[ChangeEvent]:
    """**T4 · ask-since.** *"Anything new since 3pm?"*

    The framework owns the cursor, not the connector — which is what makes this
    uniform across dialects that spell "changed since" five different ways.
    """
    row = scoped.session.execute(
        sqltext(
            "SELECT cursor FROM helix_capture_watermarks "
            "WHERE connection_id = :c AND entity = :e"
        ),
        {"c": connection_id, "e": entity},
    ).first()
    cursor = row.cursor if row else None

    events: list[ChangeEvent] = []
    latest = cursor
    for record in connector.read(
        config, {"object": entity, "cursor_column": cursor_column, "cursor": cursor}
    ):
        value = record.get(cursor_column)
        events.append(
            ChangeEvent(
                connection_id=connection_id, kind="row_change", entity=entity,
                op="upsert", cursor=str(value), observed_at=_as_dt(value),
                capture_tier="T4", lake_id=lake_id,
            )
        )
        if value is not None and (latest is None or str(value) > str(latest)):
            latest = str(value)

    if latest and latest != cursor:
        _set_watermark(scoped, connection_id, entity, latest)

    return events


def snapshot_diff(
    scoped: TenantSession,
    *,
    connection_id: uuid.UUID,
    connector,
    config: dict[str, Any],
    entity: str,
    key_column: str,
    lake_id: uuid.UUID | None = None,
) -> list[ChangeEvent]:
    """**T5 · compare.** For sources with no change signal at all.

    Photograph the shelf, compare with yesterday's photograph. Expensive and
    slow — and the **only** tier that detects deletions on a source without a
    change feed, which is why it exists rather than being written off as crude.
    """
    previous_row = scoped.session.execute(
        sqltext(
            "SELECT content_hash FROM helix_capture_watermarks "
            "WHERE connection_id = :c AND entity = :e"
        ),
        {"c": connection_id, "e": entity},
    ).first()
    previous: dict[str, str] = json.loads(previous_row.content_hash) if (
        previous_row and previous_row.content_hash
    ) else {}

    current: dict[str, str] = {}
    for record in connector.read(config, {"object": entity, "limit": 100_000}):
        key = str(record.get(key_column))
        current[key] = hashlib.sha256(
            json.dumps(record, sort_keys=True, default=str).encode()
        ).hexdigest()[:16]

    events: list[ChangeEvent] = []
    for key, digest in current.items():
        if key not in previous:
            events.append(_snap(connection_id, entity, key, "insert", lake_id))
        elif previous[key] != digest:
            events.append(_snap(connection_id, entity, key, "update", lake_id))

    # The half a watermark poll cannot see.
    for key in previous.keys() - current.keys():
        events.append(_snap(connection_id, entity, key, "delete", lake_id))

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_capture_watermarks
              (id, org_id, connection_id, entity, content_hash, last_captured_at, data_class)
            VALUES (:id, :org, :c, :e, :hash, now(), 'operational_metadata')
            ON CONFLICT (org_id, connection_id, entity)
            DO UPDATE SET content_hash = EXCLUDED.content_hash,
                          last_captured_at = now()
            """
        ),
        {"id": uuid.uuid4(), "org": scoped.org_id, "c": connection_id, "e": entity,
         "hash": json.dumps(current)},
    )
    return events


def _snap(connection_id, entity, key, op, lake_id) -> ChangeEvent:
    return ChangeEvent(
        connection_id=connection_id, kind="row_change", entity=entity, op=op,
        cursor=key, observed_at=datetime.now(timezone.utc), capture_tier="T5",
        lake_id=lake_id, detail={"key": key},
    )


def _set_watermark(scoped, connection_id, entity, cursor) -> None:
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_capture_watermarks
              (id, org_id, connection_id, entity, cursor, last_captured_at, data_class)
            VALUES (:id, :org, :c, :e, :cur, now(), 'operational_metadata')
            ON CONFLICT (org_id, connection_id, entity)
            DO UPDATE SET cursor = EXCLUDED.cursor, last_captured_at = now()
            """
        ),
        {"id": uuid.uuid4(), "org": scoped.org_id, "c": connection_id,
         "e": entity, "cur": cursor},
    )


# --------------------------------------------------------------------------- #
#  Incremental derivation
# --------------------------------------------------------------------------- #
def plan_derivation(
    scoped: TenantSession, *, lake_id: uuid.UUID, connection_id: uuid.UUID | None = None
) -> list[uuid.UUID]:
    """Map → plan → gate. **Debounced.**

    Ten thousand row-changes in one table collapse into **one** refresh job.
    Without that, a bulk load produces ten thousand jobs, each re-deriving the
    same concept, and the queue never drains.

    The gate is the important half: *data-level* changes are planned to run
    automatically, *meaning-level* ones are planned as **gated** and open a
    review task. A new column is new meaning, and applying it unreviewed is how
    a lake starts answering differently with nobody having decided that.
    """
    pending = scoped.session.execute(
        sqltext(
            """
            SELECT id, kind, entity, connection_id
            FROM helix_change_events
            WHERE lake_id = :lake
              AND (CAST(:conn AS uuid) IS NULL OR connection_id = CAST(:conn AS uuid))
              AND processed_at IS NULL AND dead_lettered_at IS NULL
            ORDER BY captured_at
            LIMIT 50000
            """
        ),
        {"lake": lake_id, "conn": connection_id},
    ).all()

    if not pending:
        return []

    # Debounce: one job per (connection, entity, meaning-level?) rather than one
    # per event.
    buckets: dict[tuple, list[uuid.UUID]] = {}
    for e in pending:
        key = (e.connection_id, e.entity, e.kind in MEANING_LEVEL)
        buckets.setdefault(key, []).append(e.id)

    job_ids: list[uuid.UUID] = []
    for (conn_id, entity, meaning), event_ids in buckets.items():
        job_id = uuid.uuid4()
        affected = _affected_concepts(scoped, lake_id=lake_id, entity=entity)

        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_derivation_jobs
                  (id, org_id, lake_id, connection_id, trigger_kind, event_count,
                   affected_concept_ids, meaning_level, state, data_class)
                VALUES (:id, :org, :lake, :conn, :trig, :n, CAST(:aff AS jsonb),
                        :meaning, :state, 'operational_metadata')
                """
            ),
            {
                "id": job_id, "org": scoped.org_id, "lake": lake_id, "conn": conn_id,
                "trig": "schema_drift" if meaning else "change_event",
                "n": len(event_ids),
                "aff": json.dumps([str(a) for a in affected]),
                "meaning": meaning,
                # Meaning-level work is queued as GATED: it does not run until a
                # human has looked. Data-level work is queued to run.
                "state": "gated" if meaning else "queued",
            },
        )

        if meaning:
            _open_review(scoped, lake_id=lake_id, job_id=job_id, entity=entity,
                         affected=affected, event_count=len(event_ids))

        scoped.session.execute(
            sqltext("UPDATE helix_change_events SET processed_at = now() WHERE id = ANY(:ids)"),
            {"ids": event_ids},
        )
        job_ids.append(job_id)

    return job_ids


def _affected_concepts(scoped, *, lake_id: uuid.UUID, entity: str) -> list[uuid.UUID]:
    """Which concepts a change to this source object touches.

    Walks the dependency closure the lake already encodes rather than
    re-deriving everything: that is what makes derivation *incremental* instead
    of a nightly rebuild wearing a different name.
    """
    roots = scoped.session.execute(
        sqltext(
            """
            SELECT id FROM helix_concepts
            WHERE lake_id = :lake AND recorded_to IS NULL
              AND (title = :entity OR path LIKE '%' || :entity)
            """
        ),
        {"lake": lake_id, "entity": entity},
    ).scalars().all()

    if not roots:
        return []

    dependents = scoped.session.execute(
        sqltext(
            """
            WITH RECURSIVE up AS (
                SELECT e.from_concept_id AS id, 1 AS d,
                       ARRAY[e.to_concept_id, e.from_concept_id] AS seen
                FROM helix_edges e
                JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                WHERE e.to_concept_id = ANY(:roots)
                  AND et.family IN ('grounding','governance')
                  AND e.recorded_to IS NULL AND e.proposal_state = 'accepted'
                UNION ALL
                SELECT e.from_concept_id, up.d + 1, up.seen || e.from_concept_id
                FROM up
                JOIN helix_edges e ON e.to_concept_id = up.id
                JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                WHERE up.d < 5
                  AND NOT (e.from_concept_id = ANY(up.seen))
                  AND et.family IN ('grounding','governance')
                  AND e.recorded_to IS NULL AND e.proposal_state = 'accepted'
            )
            SELECT DISTINCT id FROM up
            """
        ),
        {"roots": roots},
    ).scalars().all()

    return list({*roots, *dependents})


def _open_review(scoped, *, lake_id, job_id, entity, affected, event_count) -> None:
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_review_queue_items
              (id, org_id, lake_id, kind, dedupe_key, subject_kind, subject_id,
               title, summary, origin_signal, channel, evidence_refs, confidence,
               state, data_class)
            VALUES (:id, :org, :lake, 'schema_drift', :dedupe, 'derivation_job',
                    :job, :title, :summary, 'drift', 'context_edit',
                    CAST(:ev AS jsonb), 0.95, 'open', 'operational_metadata')
            ON CONFLICT DO NOTHING
            """
        ),
        {
            "id": uuid.uuid4(), "org": scoped.org_id, "lake": lake_id,
            "dedupe": f"schema_drift:{entity}", "job": job_id,
            "title": f"Meaning-level change on {entity}",
            "summary": (
                f"{event_count} change(s) on {entity} alter what the lake means, "
                f"not just what it counts. {len(affected)} concept(s) depend on it. "
                "Data-level changes flowed automatically; this one waits for you."
            ),
            "ev": json.dumps({"job_id": str(job_id), "entity": entity,
                              "affected": [str(a) for a in affected]}),
        },
    )


def measure_freshness(
    scoped: TenantSession, *, connection_id: uuid.UUID, lake_id: uuid.UUID | None = None
) -> dict[str, Any]:
    """Declared tier vs **achieved** lag, side by side.

    Publishing both is the point. A declared tier alone is a promise; the
    observed p95 is whether it was kept, and a connection that claims "live" and
    delivers hourly should say so on its own page rather than be discovered.
    """
    row = scoped.session.execute(
        sqltext(
            """
            SELECT capture_tier,
                   percentile_disc(0.5) WITHIN GROUP (
                       ORDER BY EXTRACT(EPOCH FROM (captured_at - observed_at))) AS p50,
                   percentile_disc(0.95) WITHIN GROUP (
                       ORDER BY EXTRACT(EPOCH FROM (captured_at - observed_at))) AS p95
            FROM helix_change_events
            WHERE connection_id = :c AND observed_at IS NOT NULL
              AND captured_at > now() - interval '7 days'
            GROUP BY capture_tier
            """
        ),
        {"c": connection_id},
    ).first()

    if row is None:
        return {"measured": False, "note": "no observed events in the last 7 days"}

    target = {"T1": 60, "T2": 120, "T3": 60, "T4": 3600, "T5": 86400, "T6": 300}.get(
        row.capture_tier or "T5", 86400
    )
    p95 = int(row.p95 or 0)

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_freshness_slos
              (id, org_id, connection_id, lake_id, declared_tier, target_seconds,
               observed_p50_seconds, observed_p95_seconds, measured_at, breaching,
               data_class)
            VALUES (:id, :org, :c, :lake, :tier, :target, :p50, :p95, now(), :breach,
                    'operational_metadata')
            """
        ),
        {
            "id": uuid.uuid4(), "org": scoped.org_id, "c": connection_id, "lake": lake_id,
            "tier": row.capture_tier or "T5", "target": target,
            "p50": int(row.p50 or 0), "p95": p95, "breach": p95 > target,
        },
    )

    return {
        "measured": True, "declared_tier": row.capture_tier,
        "target_seconds": target, "observed_p95_seconds": p95,
        "breaching": p95 > target,
        "label": (
            f"{row.capture_tier} · achieved p95 {p95}s against a {target}s target"
        ),
    }


def _as_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return None
