"""Platform metadata models — the governance spine of Cortex.

These tables index and govern the OKF bundles that live on disk (git-backed).
The markdown files remain the portable source of truth; this schema is the
runtime index + RBAC + approval + audit layer over them.

Design notes
------------
* A **Concept** row mirrors one OKF ``.md`` file. ``path`` is its identity
  within a bundle (unique per bundle), exactly as the OKF spec dictates.
* Enterprise governance (owner, sensitivity, status, verified, validity window)
  is stored in first-class columns AND round-tripped into the file's frontmatter
  as extension keys, so nothing is lost on export.
* Enum-like fields are plain strings with documented constants (portable across
  SQLite and Postgres without migration friction).
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- #
#  Controlled vocabularies (documented constants, stored as strings)
# --------------------------------------------------------------------------- #
class Role:
    ADMIN = "admin"          # platform/tenancy admin
    CREATOR = "creator"      # knowledge engineer / context creator
    OWNER = "owner"          # domain owner / approver
    STEWARD = "steward"      # data steward (sensitivity, anti-patterns)
    CONSUMER = "consumer"    # talk-to-data user / external agent
    AUDITOR = "auditor"      # compliance, read-only
    ALL = {ADMIN, CREATOR, OWNER, STEWARD, CONSUMER, AUDITOR}


class ConceptStatus:
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class Sensitivity:
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    PII = "pii"


class ProductStatus:
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class RequestStatus:
    OPEN = "open"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    MERGED = "merged"


# Common OKF concept `type` values used by the MVP (open set — not enforced).
CONCEPT_TYPES = [
    "Source Table", "Source View", "Metric", "Entity", "Relationship",
    "Glossary Term", "Business Rule", "Anti-Pattern", "Document", "Playbook",
    "Decision Record",
]


# --------------------------------------------------------------------------- #
#  Tenancy & identity
# --------------------------------------------------------------------------- #
class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    bundles: Mapped[list["Bundle"]] = relationship(back_populates="workspace")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    role: Mapped[str] = mapped_column(String(40), default=Role.CONSUMER)
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), default=None)
    token_budget: Mapped[int | None] = mapped_column(Integer, default=None)  # consumer/agent budget
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# --------------------------------------------------------------------------- #
#  Knowledge: bundles, concepts, links
# --------------------------------------------------------------------------- #
class Bundle(Base):
    """An OKF bundle (knowledge base) for a workspace — a directory of concepts."""

    __tablename__ = "bundles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    slug: Mapped[str] = mapped_column(String(80), index=True)
    path: Mapped[str] = mapped_column(String(500))  # on-disk directory
    okf_version: Mapped[str] = mapped_column(String(20), default="0.1")
    domain: Mapped[str | None] = mapped_column(String(80), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    workspace: Mapped["Workspace"] = relationship(back_populates="bundles")
    concepts: Mapped[list["Concept"]] = relationship(back_populates="bundle", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("workspace_id", "slug", name="uq_bundle_ws_slug"),)


class Concept(Base):
    """One OKF ``.md`` concept. ``path`` is its identity within the bundle."""

    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(ForeignKey("bundles.id"), index=True)
    path: Mapped[str] = mapped_column(String(500), index=True)  # e.g. tables/hr__dim_employee.md

    # --- OKF frontmatter (first-class) ---
    type: Mapped[str] = mapped_column(String(80))               # REQUIRED by OKF
    title: Mapped[str | None] = mapped_column(String(300), default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    resource: Mapped[str | None] = mapped_column(String(1000), default=None)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    timestamp: Mapped[str | None] = mapped_column(String(40), default=None)  # ISO-8601

    # Full frontmatter (incl. unknown/extension keys) for lossless round-trip.
    frontmatter: Mapped[dict] = mapped_column(JSON, default=dict)
    body: Mapped[str] = mapped_column(Text, default="")

    # --- enterprise governance (extension keys, also mirrored to frontmatter) ---
    status: Mapped[str] = mapped_column(String(30), default=ConceptStatus.DRAFT, index=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    sensitivity: Mapped[str] = mapped_column(String(30), default=Sensitivity.INTERNAL)
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    domain: Mapped[str | None] = mapped_column(String(80), default=None)
    version: Mapped[str] = mapped_column(String(20), default="0.1.0")
    valid_from: Mapped[str | None] = mapped_column(String(40), default=None)  # bi-temporal
    valid_to: Mapped[str | None] = mapped_column(String(40), default=None)
    is_stub: Mapped[bool] = mapped_column(Boolean, default=False)  # ghost node for a broken link

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    bundle: Mapped["Bundle"] = relationship(back_populates="concepts")

    __table_args__ = (UniqueConstraint("bundle_id", "path", name="uq_concept_bundle_path"),)


class ConceptLink(Base):
    """A directed edge in the knowledge graph, harvested from in-body markdown links."""

    __tablename__ = "concept_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(ForeignKey("bundles.id"), index=True)
    src_concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"), index=True)
    dst_path: Mapped[str] = mapped_column(String(500))                       # normalized target path
    dst_concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id"), default=None)  # null = stub
    link_text: Mapped[str | None] = mapped_column(String(300), default=None)
    kind: Mapped[str] = mapped_column(String(40), default="link")            # link | tag


# --------------------------------------------------------------------------- #
#  Context Products (compiled, versioned, tested briefing packs)
# --------------------------------------------------------------------------- #
class ContextProduct(Base):
    __tablename__ = "context_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(ForeignKey("bundles.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(100), index=True)
    purpose: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(30), default=ProductStatus.DRAFT)
    concept_paths: Mapped[list] = mapped_column(JSON, default=list)  # curated subset
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # Sharing gate — a product is invisible to external consumers until an owner
    # publishes AND shares it. The share_token authenticates agent developers.
    shared: Mapped[bool] = mapped_column(Boolean, default=False)
    share_token: Mapped[str | None] = mapped_column(String(64), default=None)
    shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class ProductVersion(Base):
    __tablename__ = "product_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("context_products.id"), index=True)
    version: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30), default=ProductStatus.DRAFT)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    created_by: Mapped[str | None] = mapped_column(String(200), default=None)
    approved_by: Mapped[str | None] = mapped_column(String(200), default=None)
    export_path: Mapped[str | None] = mapped_column(String(500), default=None)  # exported OKF bundle
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class GoldenTest(Base):
    __tablename__ = "golden_tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("context_products.id"), index=True)
    question: Mapped[str] = mapped_column(Text)
    expected: Mapped[str | None] = mapped_column(Text, default=None)
    last_result: Mapped[str | None] = mapped_column(String(20), default=None)  # pass | fail | unknown
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    last_answer: Mapped[str | None] = mapped_column(Text, default=None)  # actual answer from last run
    last_score: Mapped[float | None] = mapped_column(Float, default=None)  # LLM-judge score 0..1


# --------------------------------------------------------------------------- #
#  Governance: approvals, change requests, anti-patterns, decision ledger, audit
# --------------------------------------------------------------------------- #
class ChangeRequest(Base):
    """A consumer-initiated or creator-initiated request to change knowledge."""

    __tablename__ = "change_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("context_products.id"), default=None)
    concept_path: Mapped[str | None] = mapped_column(String(500), default=None)
    kind: Mapped[str] = mapped_column(String(40), default="feedback")  # feedback | edit | new | deprecate
    title: Mapped[str] = mapped_column(String(300))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)   # proposed change / offending answer
    ledger_id: Mapped[int | None] = mapped_column(ForeignKey("decision_ledger.id"), default=None)
    status: Mapped[str] = mapped_column(String(20), default=RequestStatus.OPEN, index=True)
    submitted_by: Mapped[str | None] = mapped_column(String(200), default=None)
    resolved_by: Mapped[str | None] = mapped_column(String(200), default=None)
    note: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class Approval(Base):
    """A human-in-the-loop gate on a publish / change-request / verification action."""

    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_type: Mapped[str] = mapped_column(String(40))   # product_version | concept | change_request
    subject_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(40))         # publish | verify | merge
    requested_by: Mapped[str | None] = mapped_column(String(200), default=None)
    decided_by: Mapped[str | None] = mapped_column(String(200), default=None)
    decision: Mapped[str] = mapped_column(String(20), default="pending")  # pending | approved | rejected
    note: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class AntiPattern(Base):
    """Negative knowledge — enforced at query time by the Anti-Pattern Shield."""

    __tablename__ = "anti_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(ForeignKey("bundles.id"), index=True)
    scope: Mapped[str] = mapped_column(String(80), default="global")  # table / field / join / global
    rule: Mapped[str] = mapped_column(Text)               # human-readable rule
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    blocked_field: Mapped[str | None] = mapped_column(String(300), default=None)
    blocked_join: Mapped[str | None] = mapped_column(String(300), default=None)
    created_by: Mapped[str | None] = mapped_column(String(200), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DecisionLedger(Base):
    """An immutable record of every consequential Talk-to-Data answer."""

    __tablename__ = "decision_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), default=None)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("context_products.id"), default=None)
    consumer: Mapped[str | None] = mapped_column(String(200), default=None)
    question: Mapped[str] = mapped_column(Text)
    retrieved: Mapped[list] = mapped_column(JSON, default=list)   # concept paths used
    generated_sql: Mapped[str | None] = mapped_column(Text, default=None)
    answer: Mapped[str | None] = mapped_column(Text, default=None)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    confidence: Mapped[float | None] = mapped_column(Float, default=None)
    blocked_by_shield: Mapped[bool] = mapped_column(Boolean, default=False)
    outcome: Mapped[str | None] = mapped_column(String(40), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Connector(Base):
    __tablename__ = "connectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40), default="sql")  # sql | pdf | excel
    name: Mapped[str] = mapped_column(String(160))
    dsn: Mapped[str | None] = mapped_column(String(1000), default=None)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DataSource(Base):
    """A configured connection to a client source system (Postgres, SQLite, files)."""

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))  # postgres | sqlite | files
    name: Mapped[str] = mapped_column(String(160))
    host: Mapped[str | None] = mapped_column(String(200), default=None)
    port: Mapped[int | None] = mapped_column(Integer, default=None)
    database: Mapped[str | None] = mapped_column(String(200), default=None)
    username: Mapped[str | None] = mapped_column(String(200), default=None)
    password: Mapped[str | None] = mapped_column(String(500), default=None)  # MVP: plaintext; encrypt in prod
    sslmode: Mapped[str | None] = mapped_column(String(40), default=None)
    file_path: Mapped[str | None] = mapped_column(String(600), default=None)
    status: Mapped[str] = mapped_column(String(30), default="unconfigured")  # ok | error | unconfigured
    status_detail: Mapped[str | None] = mapped_column(Text, default=None)
    table_count: Mapped[int | None] = mapped_column(Integer, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class CdcState(Base):
    """Change-Data-Capture state per data source: watermark + linked bundle + schema snapshot."""

    __tablename__ = "cdc_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    datasource_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), unique=True, index=True)
    bundle_id: Mapped[int | None] = mapped_column(ForeignKey("bundles.id"), default=None)
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), default=None)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    watermark: Mapped[int] = mapped_column(Integer, default=0)
    schema_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DocumentWatch(Base):
    """A watched drop-folder: auto-detects new/updated documents and queues them
    for human-approved incorporation via Context Ops (detect auto, apply on approval)."""

    __tablename__ = "document_watches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(ForeignKey("bundles.id"), unique=True, index=True)
    directory: Mapped[str] = mapped_column(String(600))
    seen: Mapped[dict] = mapped_column(JSON, default=dict)  # {filename: "size:mtime"} already reviewed
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_scan_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor: Mapped[str | None] = mapped_column(String(200), default=None)
    action: Mapped[str] = mapped_column(String(80))
    subject: Mapped[str | None] = mapped_column(String(300), default=None)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


__all__ = [
    "Role", "ConceptStatus", "Sensitivity", "ProductStatus", "RequestStatus", "CONCEPT_TYPES",
    "Workspace", "User", "Bundle", "Concept", "ConceptLink",
    "ContextProduct", "ProductVersion", "GoldenTest",
    "ChangeRequest", "Approval", "AntiPattern", "DecisionLedger", "Connector", "DataSource",
    "CdcState", "DocumentWatch", "AuditLog",
]
