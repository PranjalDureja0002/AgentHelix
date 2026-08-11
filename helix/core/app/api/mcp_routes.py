"""MCP — the surface any agent framework already speaks.

The strategic bet: REST needs an integration, MCP needs a mount. A team wires
the endpoint, their agent auto-discovers the tools, and **the tool description
IS the prompting** — written by us, so the guidance travels with the capability
instead of living in somebody's system prompt where it rots.

Everything here passes the same door as REST v2. Same tokens, same scopes, same
masking, same metering. MCP is a second *protocol*, never a second *policy*:
a surface that governed differently would be the way around the gate rather
than a way through it.

**The tool set is read-only, with exactly one exception.** `rate_answer` writes
a vote — a signal, not an edit. There is no `create_concept`, no `edit`, no
`delete`: a consuming agent proposes nothing and changes nothing, because the
approval engine that would have to review such a change lives on the other side
of this door.

**Tools are filtered by the caller's scopes.** An agent whose grant omits
`search:read` does not see a `search` tool it will be refused for. Advertising a
capability the caller cannot use produces a confusing failure at the worst
moment — mid-task, inside somebody else's agent framework.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from ..db.session import TenantSession
from ..errors import HelixError
from ..gateway import modes, pep
from ..ledger import Actor
from .deps import get_scoped
from .gateway_routes import _consumer

router = APIRouter(prefix="/v2/mcp", tags=["mcp"])

PROTOCOL_VERSION = "2024-11-05"


#: The tool catalogue. Descriptions are written for a MODEL to read, because
#: with MCP the description is the only prompting a consuming agent gets — and
#: a vague one produces an agent that calls the wrong tool confidently.
def _tools(product_name: str, policy: str) -> list[dict[str, Any]]:
    return [
        {
            "name": "ask_context",
            "scope": "answer:read",
            "description": (
                f"Ask a natural-language question about {product_name} and get a "
                f"governed, cited answer. Use this for ANY question about this "
                f"domain rather than guessing from memory — the answer is drawn "
                f"from the organisation's approved definitions and carries "
                f"citations you can quote. Applied policy: {policy}. "
                f"If the question is ambiguous the tool asks you to clarify "
                f"rather than guessing."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "question": {"type": "string",
                                 "description": "The question, in plain language."},
                },
                "required": ["question"],
            },
        },
        {
            "name": "search_concepts",
            "scope": "search:read",
            "description": (
                f"Search {product_name} for concepts by meaning, not keyword. "
                f"Returns concept paths and summaries. Use this when you want to "
                f"read the definitions yourself and reason over them, rather "
                f"than having an answer synthesised for you."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "default": 10, "maximum": 50},
                },
                "required": ["query"],
            },
        },
        {
            "name": "get_concept",
            "scope": "concept:read",
            "description": (
                "Fetch one concept in full by its path, including its definition, "
                "what it is NOT, its owner and its certification state. Read the "
                "'not' section: it is the correction most often needed and the "
                "one similarity search discards."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
        {
            "name": "list_index",
            "scope": "index:read",
            "description": (
                f"The table of contents for {product_name}. Call this FIRST if "
                f"you are unsure what this product covers — it is cheaper than "
                f"searching blindly and tells you whether the answer is here at "
                f"all."
            ),
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "traverse_graph",
            "scope": "traverse:read",
            "description": (
                "Follow typed relationships from a concept — what governs it, "
                "what it measures, what it is part of. Use this when a question "
                "is about how things RELATE rather than what one thing means."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "from_path": {"type": "string"},
                    "depth": {"type": "integer", "default": 2, "maximum": 3},
                },
                "required": ["from_path"],
            },
        },
        # The two OKF tools stay separate rather than becoming one
        # `okf_report`, because they answer different questions to different
        # audiences. `okf_validate` answers "may I consume this at all?" — three
        # rules, a yes or a no. `okf_health` answers "is the content in good
        # shape?" — nine advisory signals that MUST NOT stop consumption.
        # Merging them would put a broken link in front of an agent deciding
        # whether the bundle is legible, which is exactly the confusion §11
        # exists to prevent.
        {
            "name": "okf_validate",
            "scope": "index:read",
            "description": (
                "Check this product's knowledge against the OKF v0.2 "
                "specification. Only three things can fail: an unparseable "
                "frontmatter block, a concept with no `type`, or a malformed "
                "reserved file. Unknown types, unknown keys and broken links "
                "are NOT failures — the spec forbids rejecting a bundle for "
                "them. Call this before you decide whether you can rely on the "
                "structure; call okf_health to judge the content."
            ),
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "okf_health",
            "scope": "index:read",
            "description": (
                "Documentation-health signals for this product: stale, aging "
                "and undated concepts, unverified and deprecated ones, broken "
                "links, orphans, missing descriptions and untyped entries. "
                "Every one is advisory. None of it makes the knowledge invalid "
                "or means you should withhold an answer — it tells you how "
                "much weight to put on what you read, and what to say about "
                "confidence."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "as_of": {
                        "type": "string",
                        "description": "ISO date to judge staleness against; "
                                       "defaults to today.",
                    },
                    "signal": {
                        "type": "string",
                        "description": "Return the full findings for one "
                                       "signal instead of counts only.",
                        "enum": ["stale", "aging", "undated", "unverified",
                                 "deprecated", "broken_links", "orphans",
                                 "missing_descriptions", "untyped"],
                    },
                },
            },
        },
        {
            "name": "rate_answer",
            "scope": "feedback:write",
            "description": (
                "Record a human's thumbs up or down on an answer, using the "
                "ledger_id that answer returned. Pass a human's judgement "
                "straight through — this is a signal that feeds the learning "
                "loop, and it never edits the underlying meaning."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "ledger_id": {"type": "string"},
                    "vote": {"type": "string", "enum": ["up", "down"]},
                    "reason": {"type": "string"},
                },
                "required": ["ledger_id", "vote"],
            },
        },
    ]


class McpRequest(BaseModel):
    """JSON-RPC 2.0, which is what MCP speaks."""

    jsonrpc: str = Field(default="2.0")
    id: Any = None
    method: str
    params: dict[str, Any] = Field(default_factory=dict)


@router.get("/{product_id}/manifest")
def manifest(
    product_id: uuid.UUID, request: Request,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What this consumer's MCP mount exposes.

    Served per-token rather than per-product: two agents holding different
    grants on the same product see different tool sets, because the tools they
    can actually call differ. A shared manifest would advertise capabilities one
    of them is refused for.
    """
    consumer = _consumer(request, scoped)
    decision = pep.authorise(scoped, consumer, product_id=product_id,
                             scope="index:read")
    name, policy = _product_context(scoped, consumer, product_id, decision)

    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": {"name": f"helix-{name}", "version": "2.0.0"},
        "capabilities": {"tools": {"listChanged": False}},
        "tools": [
            {k: v for k, v in t.items() if k != "scope"}
            for t in _tools(name, policy) if consumer.may(t["scope"])
        ],
        "consumer": consumer.name,
        "stage": consumer.stage,
        # Stated on the manifest so a developer mounting this knows before their
        # first call, not after a confusing answer.
        "policy_note": (
            f"Every tool passes the same policy door as the REST surface: "
            f"{policy}. Answers are metered and ledgered."
        ),
    }


@router.post("/{product_id}")
def rpc(
    product_id: uuid.UUID, body: McpRequest, request: Request,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """The JSON-RPC endpoint an agent framework mounts."""
    consumer = _consumer(request, scoped)

    def result(payload: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": body.id, "result": payload}

    def error(code: int, message: str, data: Any = None) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": body.id,
                "error": {"code": code, "message": message, "data": data}}

    if body.method == "initialize":
        decision = pep.authorise(scoped, consumer, product_id=product_id,
                                 scope="index:read")
        name, policy = _product_context(scoped, consumer, product_id, decision)
        return result({
            "protocolVersion": PROTOCOL_VERSION,
            "serverInfo": {"name": f"helix-{name}", "version": "2.0.0"},
            "capabilities": {"tools": {"listChanged": False}},
            "instructions": (
                f"This server exposes {name}, a governed context product. Prefer "
                f"its tools over your own knowledge for anything in this domain: "
                f"the answers are the organisation's approved definitions and "
                f"carry citations. {policy}"
            ),
        })

    if body.method == "tools/list":
        decision = pep.authorise(scoped, consumer, product_id=product_id,
                                 scope="index:read")
        name, policy = _product_context(scoped, consumer, product_id, decision)
        return result({"tools": [
            {k: v for k, v in t.items() if k != "scope"}
            for t in _tools(name, policy) if consumer.may(t["scope"])
        ]})

    if body.method != "tools/call":
        return error(-32601, f"Method {body.method!r} is not supported.",
                     {"supported": ["initialize", "tools/list", "tools/call"]})

    tool = body.params.get("name", "")
    args = body.params.get("arguments", {}) or {}
    started = time.monotonic()

    scope_for = {t["name"]: t["scope"] for t in _tools("", "")}
    scope = scope_for.get(tool)
    if scope is None:
        return error(-32602, f"No tool named {tool!r}.",
                     {"available": sorted(scope_for)})

    try:
        decision = pep.authorise(scoped, consumer, product_id=product_id,
                                 scope=scope)
        if not decision.allowed:
            pep.record_call(scoped, consumer, surface="mcp", operation=tool,
                            outcome="refused", product_id=product_id)
            # A refusal as a tool RESULT rather than a protocol error: the
            # model reads it, understands it cannot do this, and says so to the
            # human — instead of the framework treating it as a transport fault
            # and retrying.
            return result({
                "content": [{"type": "text", "text":
                             f"{decision.denial_message} {decision.remediation}"}],
                "isError": True,
            })

        grant = decision.as_grant()
        payload = _dispatch(scoped, consumer, grant, tool, args, product_id)

        pep.record_call(
            scoped, consumer, surface="mcp", operation=tool, outcome="answer",
            product_id=product_id, grant_id=grant.id,
            latency_ms=int((time.monotonic() - started) * 1000),
            actions=decision.actions,
            ledger_entry_id=(uuid.UUID(payload["ledger_id"])
                             if isinstance(payload, dict) and payload.get("ledger_id")
                             else None),
        )
        return result({
            "content": [{"type": "text", "text": _render(tool, payload)}],
            "structuredContent": payload,
            "isError": False,
        })

    except HelixError as exc:
        pep.record_call(scoped, consumer, surface="mcp", operation=tool,
                        outcome="error", product_id=product_id)
        return result({
            "content": [{"type": "text",
                         "text": f"{exc.message} {getattr(exc, 'remediation', '')}"}],
            "isError": True,
        })


def _dispatch(
    scoped: TenantSession, consumer, grant, tool: str,
    args: dict[str, Any], product_id: uuid.UUID,
) -> Any:
    if tool == "ask_context":
        return modes.ask(
            scoped, question=str(args.get("question", "")), grant=grant,
            actor=Actor("service_account", str(consumer.service_account_id)))
    if tool == "search_concepts":
        return modes.search(scoped, query=str(args.get("query", "")), grant=grant,
                            limit=min(int(args.get("limit", 10)), 50))
    if tool == "get_concept":
        return modes.get_concept(scoped, path=str(args.get("path", "")), grant=grant)
    if tool == "list_index":
        return modes.index(scoped, grant=grant)
    if tool == "traverse_graph":
        return modes.traverse(scoped, grant=grant,
                              from_path=str(args.get("from_path", "")),
                              depth=min(int(args.get("depth", 2)), 3))
    if tool in ("okf_validate", "okf_health"):
        from datetime import date  # noqa: PLC0415

        from ..okf import conformance, exporter  # noqa: PLC0415

        bundle = exporter.bundle_for_lake(scoped, lake_id=grant.lake_id)
        if tool == "okf_validate":
            return conformance.check_conformance(bundle).as_dict()

        as_of = args.get("as_of")
        report = conformance.health(
            bundle, as_of=date.fromisoformat(as_of) if as_of else None)
        payload = report.as_dict()
        signal = args.get("signal")
        # Counts by default, findings only on request. A health report that
        # always returned every finding would put thousands of lines into an
        # agent's context to answer a question that is usually "is anything
        # wrong?" — and the agent would then have no room left for the answer.
        if signal in payload:
            return {"signal": signal, "counts": payload["counts"],
                    "findings": payload[signal]}
        return {"counts": payload["counts"], "concepts": payload.get("concepts"),
                "note": "Advisory only — none of this invalidates the "
                        "knowledge. Pass `signal` to see the concepts behind a "
                        "count."}

    if tool == "rate_answer":
        from sqlalchemy import text as sqltext

        n = scoped.session.execute(
            sqltext("UPDATE helix_consumption_calls "
                    "   SET feedback_vote = :v, feedback_reason = :r, "
                    "       feedback_at = now() "
                    " WHERE org_id = :org AND ledger_entry_id = :lid "
                    "   AND service_account_id = :sa"),
            {"v": args.get("vote"), "r": args.get("reason"),
             "org": consumer.org_id, "lid": args.get("ledger_id"),
             "sa": consumer.service_account_id},
        ).rowcount
        return {"recorded": bool(n),
                "note": "A signal, not an edit. Nothing in the graph changes."}
    return {}


def _render(tool: str, payload: Any) -> str:
    """A text rendering beside the structured one.

    Both, deliberately: `structuredContent` is what a capable client parses, and
    the text block is what a client that ignores it shows the model. Returning
    only structured content means an older framework surfaces nothing at all.
    """
    if not isinstance(payload, dict):
        return str(payload)
    if tool == "ask_context":
        lines = [payload.get("answer") or "(no grounded answer)"]
        cites = payload.get("citations") or []
        if cites:
            lines.append("\nSources:")
            lines += [f"  · {c.get('path', c)} {c.get('version', '')}".rstrip()
                      for c in cites[:8]]
        if payload.get("policy_actions"):
            lines.append(f"\nPolicy applied: {'; '.join(payload['policy_actions'])}")
        if payload.get("ledger_id"):
            lines.append(f"\nledger_id: {payload['ledger_id']} "
                         f"(use it with rate_answer)")
        return "\n".join(lines)
    if tool in ("search_concepts", "list_index"):
        items = payload.get("results") or payload.get("concepts") or payload.get("items") or []
        if not items:
            return "Nothing found."
        return "\n".join(
            f"· {i.get('path', '')} — {i.get('title', '')}"
            f"{': ' + i['summary'] if i.get('summary') else ''}"
            for i in items[:25] if isinstance(i, dict))
    if tool == "okf_validate":
        if payload.get("conformant"):
            return (f"Conformant with OKF v{payload.get('checked_version')} "
                    f"across {payload.get('concepts')} concepts. Every file "
                    f"parses, every one carries a type, reserved files are "
                    f"well-formed. You can rely on the structure.")
        return "\n".join(
            [f"NOT conformant — {len(payload.get('errors') or [])} error(s):"]
            + [f"  · {e.get('concept')}: {e.get('message')}"
               for e in (payload.get("errors") or [])[:15]])
    if tool == "okf_health":
        counts = payload.get("counts") or {}
        live = {k: v for k, v in counts.items() if v}
        if not live:
            return ("Nothing to report — every concept is typed, described, "
                    "linked and current.")
        head = "Advisory health signals (none of these invalidate anything):\n"
        head += "\n".join(f"  · {k.replace('_', ' ')}: {v}"
                          for k, v in sorted(live.items()))
        findings = payload.get("findings")
        if findings:
            head += f"\n\n{payload.get('signal')}:\n" + "\n".join(
                f"  · {f.get('concept')} — {f.get('message')}"
                for f in findings[:30])
        return head
    return str(payload)


def _product_context(
    scoped: TenantSession, consumer, product_id: uuid.UUID, decision
) -> tuple[str, str]:
    from sqlalchemy import text as sqltext

    name = scoped.session.execute(
        sqltext("SELECT name FROM helix_context_products "
                " WHERE org_id = :org AND id = :id"),
        {"org": consumer.org_id, "id": product_id},
    ).scalar() or "this product"

    grant = decision.grant or {}
    policy = pep.MaskingPolicy(grant.get("masking_policy") or {}).describe()
    return name, policy


@router.get("/{product_id}/client-config")
def client_config(
    product_id: uuid.UUID, request: Request,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Copy-paste configuration for the common agent frameworks.

    The last mile of developer experience. A team that has to work out the
    header format from an OpenAPI document will get it wrong once and blame the
    platform, so the snippet is generated with their own product id in it.

    The token is deliberately NOT embedded: a config blob containing a live
    credential ends up in a git repository within the week.
    """
    consumer = _consumer(request, scoped)
    base = "https://helix.pwc.com"

    return {
        "claude_code": {
            "note": "Add to .mcp.json in your project root, or run "
                    "`claude mcp add`. Set HELIX_TOKEN in your environment — "
                    "never paste a token into a file you might commit.",
            "config": {
                "mcpServers": {
                    "helix": {
                        "type": "http",
                        "url": f"{base}/v2/mcp/{product_id}",
                        "headers": {"Authorization": "Bearer ${HELIX_TOKEN}"},
                    }
                }
            },
        },
        "langgraph": {
            "note": "MultiServerMCPClient auto-discovers the tools; you do not "
                    "name them.",
            "snippet": (
                "from langchain_mcp_adapters.client import MultiServerMCPClient\n\n"
                "client = MultiServerMCPClient({\n"
                '    "helix": {\n'
                f'        "url": "{base}/v2/mcp/{product_id}",\n'
                '        "transport": "streamable_http",\n'
                '        "headers": {"Authorization": f"Bearer {os.environ[\'HELIX_TOKEN\']}"},\n'
                "    }\n"
                "})\n"
                "tools = await client.get_tools()"
            ),
        },
        "curl": {
            "note": "Obtain a token, then call any tool.",
            "snippet": (
                f'TOKEN=$(curl -s {base}/v2/oauth/token \\\n'
                '  -H "Content-Type: application/json" \\\n'
                '  -d \'{"grant_type":"client_credentials",'
                '"client_id":"...","client_secret":"..."}\' | jq -r .access_token)\n\n'
                f'curl {base}/v2/mcp/{product_id} \\\n'
                '  -H "Authorization: Bearer $TOKEN" \\\n'
                '  -d \'{"jsonrpc":"2.0","id":1,"method":"tools/call",'
                '"params":{"name":"ask_context","arguments":'
                '{"question":"..."}}}\''
            ),
        },
        "tools_available": [
            t["name"] for t in _tools("", "") if consumer.may(t["scope"])
        ],
        "stage": consumer.stage,
    }
