"""Neo4j + GraphRAG — **registered, deliberately not implemented.**

This file is a contract, not a stub. It exists so that:

* the method appears in the picker, greyed, saying what it needs — rather than
  being invisible, which would read as "not planned";
* whoever implements it changes **this file only**. The SPI, the registry, the
  product column, the picker, the graph explorer and the evaluation harness all
  work already and none of them know anything about Neo4j;
* every entry point raises :class:`MethodUnavailable` with a remediation, so a
  caller that reaches one gets a typed refusal naming the gap — never an empty
  result that looks like a successful compile of nothing.

**What implementing it involves**

1. Delete the `_unavailable` calls and fill the three methods below.
2. Connect through the **Catalogue**, not through config: a Neo4j connection is
   registered like any other source, its credential goes to the vault seam, and
   `available()` becomes "is there an active neo4j connection in this
   workspace". Reading a URI and password from environment variables would put
   one customer's database in a process-wide global, which is the one thing
   multi-tenancy cannot survive.
3. Isolate per product. Neo4j has no row-level security, so isolation has to be
   structural — a database per tenant, or a label/property predicate applied on
   **every** query with a test that proves no query omits it. This is the part
   to get right first; everything else is mechanical.
4. `retrieve()` is what the evaluation harness compares. Return the same shape
   the other methods do — `path`, `title`, `why` — or the comparison screen
   cannot line it up beside them.

**What must NOT change**: tenancy, the ledger, and the MEDIATE checkpoint are
shared by every method. A GraphRAG pipeline that merges entities automatically
because the embedding said they matched is exactly what MEDIATE exists to
prevent.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from .registry import CompilationMethod, CompileOutcome, GraphView, MethodUnavailable, register

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession


_REMEDIATION = (
    "Register a Neo4j connection in Catalogue → Connections, then implement "
    "app/compile/method_neo4j.py. The picker, the graph explorer and the "
    "evaluation harness already work — only this file is missing."
)


class Neo4jGraphRag:
    key = "neo4j_graphrag"
    label = "Neo4j + GraphRAG"
    description = (
        "Concepts and relationships in a property graph, retrieved by GraphRAG "
        "over multi-hop paths."
    )
    best_at = "Multi-hop path finding across a dense graph — 'how is A connected to D'."

    def available(self, scoped: "TenantSession") -> tuple[bool, str | None]:
        # Honest and cheap: no probing, because there is nothing to probe yet.
        # When this is implemented, replace with a check for an active neo4j
        # connection in the workspace.
        return False, "Not implemented yet — reserved for the Neo4j workstream."

    def _unavailable(self) -> MethodUnavailable:
        return MethodUnavailable(
            self.key,
            "The Neo4j + GraphRAG method has not been implemented.",
            _REMEDIATION,
        )

    def compile(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        connection_ids: list[uuid.UUID],
        actor: Any,
        job_id: uuid.UUID | None = None,
    ) -> CompileOutcome:
        raise self._unavailable()

    def graph(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        limit: int = 400,
    ) -> GraphView:
        raise self._unavailable()

    def retrieve(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        question: str,
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        raise self._unavailable()


    def teardown(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None
    ) -> dict[str, Any]:
        """Idempotent no-op while unimplemented.

        Deliberately does NOT raise. Teardown runs when a product switches away
        from a method, and refusing here would block somebody leaving a method
        that never wrote anything - the one direction that must always work.
        """
        return {"removed": 0, "location": None, "note": "not implemented; nothing was written"}


METHOD: CompilationMethod = register(Neo4jGraphRag())
