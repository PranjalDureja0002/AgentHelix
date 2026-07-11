"""HR Copilot — a SEPARATE consumer app (not part of the platform).

Serves its own UI and reasons over the platform's OKF Context Lake via the
/consume API, synthesizing answers with OpenAI server-side (browsers can't call
OpenAI directly). Falls back to grounded-local synthesis if no key.

Run:  uvicorn server:app --app-dir copilot --port 5174
"""
from __future__ import annotations

import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse

HERE = Path(__file__).resolve().parent


def _load_env() -> dict:
    envp = HERE.parent / ".env"
    vals: dict = {}
    if envp.exists():
        for line in envp.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip()
    return vals


_env = _load_env()
PLATFORM = os.environ.get("CORTEX_API") or "http://localhost:8000"
OPENAI_KEY = os.environ.get("OPENAI_API_KEY") or _env.get("OPENAI_API_KEY")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL") or _env.get("OPENAI_MODEL") or "gpt-5-mini-2025-08-07"

app = FastAPI(title="HR Copilot")


@app.get("/")
def index():
    return FileResponse(HERE / "index.html")


@app.get("/brain.png")
def brain():
    return FileResponse(HERE / "brain.png")


@app.get("/llm")
def llm_status():
    return {"llm": bool(OPENAI_KEY), "model": OPENAI_MODEL if OPENAI_KEY else None}


def _is_reasoning_model(model: str) -> bool:
    m = (model or "").lower()
    return m.startswith(("gpt-5", "o1", "o3", "o4"))


def _openai_answer(question: str, context: str) -> str | None:
    try:
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_KEY)
        system = (
            "You are an HR knowledge copilot that answers from a governed OKF Context Lake. "
            "Use ONLY the CONTEXT: governed OKF concepts and, when present, a GOVERNED DATA RESULT "
            "(SQL the platform generated + the rows it returned). Rules:\n"
            "1. Be concise, accurate, and cite the concept titles / policy names you used.\n"
            "2. POLICY VERSIONS: if a policy concept shows version lineage (a current version and a "
            "superseded prior version), answer from the CURRENT version and explicitly state what "
            "changed versus the prior version and the effective date (e.g. 'notice is now 90 days, up "
            "from 60 days in the Q1 2026 version, effective 2026-04-01').\n"
            "3. TEMPORAL DATA: if the data result has dates, lay the facts out chronologically as an "
            "'as of <date>' timeline.\n"
            "4. If the context lacks the answer, say so plainly.")
        kwargs: dict = {
            "model": OPENAI_MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {question}"}],
        }
        if _is_reasoning_model(OPENAI_MODEL):
            kwargs["max_completion_tokens"] = 1500
            kwargs["reasoning_effort"] = "minimal"
        else:
            kwargs["temperature"] = 0.2
            kwargs["max_tokens"] = 600
        r = client.chat.completions.create(**kwargs)
        return (r.choices[0].message.content or "").strip()
    except Exception:  # noqa: BLE001
        return None


def _local_answer(question: str, details: list[dict]) -> str:
    if not details:
        return "I couldn't find a governed concept for that. Try headcount, attrition, compensation, or an entity."
    out = f"Based on the governed HR Context Lake, here's what applies to \"{question}\":\n\n"
    for d in details:
        out += f"• {d.get('title')} ({d.get('type')}) — {d.get('description') or ''}\n"
    out += "\nEvery statement is grounded in the cited OKF concepts below — one governed source of truth."
    return out


def _rows_to_markdown(columns: list, rows: list, limit: int = 12) -> str:
    if not columns or not rows:
        return ""
    head = rows[:limit]
    out = ["| " + " | ".join(str(c) for c in columns) + " |",
           "| " + " | ".join("---" for _ in columns) + " |"]
    for r in head:
        out.append("| " + " | ".join("" if v is None else str(v) for v in r) + " |")
    if len(rows) > limit:
        out.append(f"_(+{len(rows) - limit} more rows)_")
    return "\n".join(out)


@app.post("/answer")
async def answer(req: Request):
    body = await req.json()
    product = body.get("product")
    q = (body.get("question") or "").strip()
    reasoning: list[str] = ["Read the Context Lake index (progressive disclosure)"]
    async with httpx.AsyncClient(timeout=60) as c:
        # 1) retrieve governed concepts (policies + definitions)
        try:
            sr = (await c.get(f"{PLATFORM}/consume/search", params={"product": product, "q": q, "k": 6})).json()
        except Exception:
            return {"answer": f"Cannot reach the Cortex platform at {PLATFORM}. Start the backend and retry.",
                    "citations": [], "reasoning": [], "data": None}
        picks = (sr.get("results") or [])[:3]
        reasoning.append(f"Searched governed context for: \"{q}\"")
        details = []
        for p in picks:
            try:
                d = (await c.get(f"{PLATFORM}/consume/concept", params={"product": product, "path": p["path"]})).json()
                details.append(d)
            except Exception:
                pass
        reasoning.append(
            (f"Selected {len(picks)} concept(s): " + ", ".join(p["title"] for p in picks)) if picks
            else "No matching concepts")

        # 2) governed live data via the platform's data gateway (SQL + shield + rows)
        data = None
        try:
            dr = (await c.post(f"{PLATFORM}/consume/data", json={"product": product, "question": q})).json()
            if dr.get("sql") and dr.get("outcome") == "answered":
                data = dr
        except Exception:
            data = None

    # build the grounding context
    ctx_parts = [f"## {d.get('title')} ({d.get('type')})\n{d.get('body', '')}" for d in details]
    if data:
        reasoning.append("Ran a governed query through the platform (SQL generated from the OKF context, "
                         "checked by the Anti-Pattern Shield, executed read-only)")
        tbl = _rows_to_markdown(data.get("columns") or [], data.get("rows") or [])
        ctx_parts.append("## GOVERNED DATA RESULT\n"
                         f"SQL:\n```sql\n{data.get('sql')}\n```\n\nRows:\n{tbl}\n\n"
                         f"Platform summary: {data.get('answer')}")
    reasoning.append("Grounding the answer in citations")

    citations = [{"title": p["title"], "type": p["type"], "citation": p["citation"], "path": p["path"]} for p in picks]

    ans = None
    if OPENAI_KEY and (details or data):
        ans = _openai_answer(q, "\n\n".join(ctx_parts))
    if not ans:
        ans = (data.get("answer") if data else None) or _local_answer(q, details)
    return {"answer": ans, "citations": citations, "reasoning": reasoning,
            "data": ({"sql": data.get("sql"), "columns": data.get("columns"),
                      "rows": data.get("rows"), "citations": data.get("citations")} if data else None),
            "engine": "openai:" + OPENAI_MODEL if (OPENAI_KEY and (details or data)) else "grounded-local"}
