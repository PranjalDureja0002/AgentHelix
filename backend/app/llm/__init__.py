"""LLM provider abstraction — OpenAI (primary) with Gemini fallback.

Used by concept authoring (compile enrichment), Talk-to-Data, and document
extraction. Every call degrades gracefully to deterministic behavior if no
provider is configured.
"""
from .provider import (
    available,
    chat,
    chat_json,
    gemini_available,
    generate_sql,
    provider_name,
    synthesize,
)

__all__ = [
    "available", "provider_name", "chat", "chat_json",
    "generate_sql", "synthesize", "gemini_available",
]
