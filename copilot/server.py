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
OPENAI_MODEL = os.environ.get("OPENAI_MODEL") or _env.get("OPENAI_MODEL") or "gpt-4o-mini"

app = FastAPI(title="HR Copilot")


@app.get("/")
def index():
    return FileResponse(HERE / "index.html")


@app.get("/llm")
def llm_status():
    return {"llm": bool(OPENAI_KEY), "model": OPENAI_MODEL if OPENAI_KEY else None}


def _openai_answer(question: str, context: str) -> str | None:
    try:
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_KEY)
        system = ("You are an HR knowledge copilot. Answer ONLY from the CONTEXT (governed OKF concepts). "
                  "Cite the concept titles you used. Be concise and accurate; if the context lacks the answer, say so.")
        r = client.chat.completions.create(
            model=OPENAI_MODEL, temperature=0.2, max_tokens=500,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {question}"}])
        return (r.choices[0].message.content or "").strip()
    except Exception as e:  # noqa: BLE001
        return None


def _local_answer(question: str, details: list[dict]) -> str:
    if not details:
        return "I couldn't find a governed concept for that. Try headcount, attrition, compensation, or an entity."
    out = f"Based on the governed HR Context Lake, here's what applies to \"{question}\":\n\n"
    for d in details:
        out += f"• {d.get('title')} ({d.get('type')}) — {d.get('description') or ''}\n"
    out += "\nEvery statement is grounded in the cited OKF concepts below — one governed source of truth."
    return out


@app.post("/answer")
async def answer(req: Request):
    body = await req.json()
    product = body.get("product")
    q = (body.get("question") or "").strip()
    async with httpx.AsyncClient(timeout=30) as c:
        try:
            sr = (await c.get(f"{PLATFORM}/consume/search", params={"product": product, "q": q, "k": 6})).json()
        except Exception:
            return {"answer": f"Cannot reach the Cortex platform at {PLATFORM}. Start the backend and retry.",
                    "citations": [], "reasoning": []}
        picks = (sr.get("results") or [])[:3]
        details = []
        for p in picks:
            try:
                d = (await c.get(f"{PLATFORM}/consume/concept", params={"product": product, "path": p["path"]})).json()
                details.append(d)
            except Exception:
                pass

    reasoning = [
        "Read the Context Lake index (progressive disclosure)",
        f"Searched governed context for: \"{q}\"",
        f"Selected {len(picks)} concept(s): " + ", ".join(p["title"] for p in picks) if picks else "No matching concepts",
        "Grounding the answer in citations",
    ]
    citations = [{"title": p["title"], "type": p["type"], "citation": p["citation"], "path": p["path"]} for p in picks]

    ans = None
    if OPENAI_KEY and details:
        ctx = "\n\n".join(f"## {d.get('title')} ({d.get('type')})\n{d.get('body', '')}" for d in details)
        ans = _openai_answer(q, ctx)
    if not ans:
        ans = _local_answer(q, details)
    return {"answer": ans, "citations": citations, "reasoning": reasoning,
            "engine": "openai:" + OPENAI_MODEL if (OPENAI_KEY and details) else "grounded-local"}
