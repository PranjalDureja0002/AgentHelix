"""Unified LLM provider — OpenAI (primary) with Gemini fallback.

Every call degrades gracefully: if no provider is configured (or a call fails),
functions return ``None`` and callers fall back to deterministic behavior. So the
platform runs with or without an LLM, and better with one.
"""
from __future__ import annotations

import json
import re

from ..config import get_settings

_SQL_FENCE = re.compile(r"```(?:sql)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def provider_name() -> str:
    s = get_settings()
    pref = (s.llm_provider or "auto").lower()
    if pref == "off":
        return "none"
    if pref in ("openai", "auto") and s.openai_api_key:
        return "openai"
    if pref in ("gemini", "auto") and s.gemini_api_key:
        return "gemini"
    return "none"


def available() -> bool:
    return provider_name() != "none"


# backwards-compatible alias (older callers)
def gemini_available() -> bool:
    return available()


def _openai_chat(system: str, user: str, json_mode: bool, temperature: float, max_tokens: int) -> str | None:
    s = get_settings()
    try:
        from openai import OpenAI

        client = OpenAI(api_key=s.openai_api_key)
        kwargs: dict = {
            "model": s.openai_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = client.chat.completions.create(**kwargs)
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return None


def _gemini_chat(system: str, user: str, json_mode: bool, temperature: float) -> str | None:
    s = get_settings()
    try:
        from google import genai

        client = genai.Client(api_key=s.gemini_api_key)
        prompt = f"{system}\n\n{user}"
        resp = client.models.generate_content(model=s.gemini_model, contents=prompt)
        return (getattr(resp, "text", "") or "").strip()
    except Exception:
        return None


def chat(system: str, user: str, *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 1200) -> str | None:
    p = provider_name()
    if p == "openai":
        return _openai_chat(system, user, json_mode, temperature, max_tokens)
    if p == "gemini":
        return _gemini_chat(system, user, json_mode, temperature)
    return None


def chat_json(system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 2000) -> dict | None:
    raw = chat(system, user, json_mode=True, temperature=temperature, max_tokens=max_tokens)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


# --------------------------------------------------------------------------- #
#  Task helpers used by Talk-to-Data
# --------------------------------------------------------------------------- #
def _extract_sql(text: str | None) -> str | None:
    if not text:
        return None
    m = _SQL_FENCE.search(text)
    candidate = (m.group(1) if m else text).strip().rstrip(";").strip()
    return candidate if candidate.lower().startswith("select") else None


def generate_sql(question: str, briefing_text: str) -> str | None:
    if not available():
        return None
    system = ("You are a governed SQL generator for a read-only analytics DB. Use ONLY the tables, "
              "columns, and approved metric definitions in the CONTEXT. Never invent columns. Respect "
              "the anti-patterns. Output ONE single read-only SELECT and nothing else.")
    out = chat(system, f"=== CONTEXT ===\n{briefing_text}\n\n=== QUESTION ===\n{question}\n\n=== SQL ===",
               temperature=0.0, max_tokens=400)
    return _extract_sql(out)


def synthesize(question: str, columns: list[str], rows: list[list]) -> str | None:
    if not available():
        return None
    preview = [dict(zip(columns, r)) for r in rows[:30]]
    system = "Answer the user's question in 1-3 concise sentences using ONLY the query result. Do not speculate."
    return chat(system, f"Question: {question}\nColumns: {columns}\nRows: {preview}\n\nAnswer:",
                temperature=0.2, max_tokens=300)
