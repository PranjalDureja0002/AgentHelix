"""Application settings.

Paths are resolved relative to the repository root so the backend behaves the
same regardless of the current working directory. Everything can be overridden
via a ``.env`` file at the repo root or real environment variables.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# app/ -> backend/ -> <repo root>
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
BUNDLES_DIR = DATA_DIR / "bundles"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Cortex — The Semantic Layer"
    app_env: str = "dev"

    # When false, the platform starts empty (no auto-seeded source/bundle) — the
    # clean state for a live demo. Set AUTO_SEED_DEMO=true for the self-demo.
    auto_seed_demo: bool = False

    # Platform metadata store (governed concept index, approvals, ledger, ...).
    database_url: str = f"sqlite:///{(DATA_DIR / 'platform.db').as_posix()}"

    # The enterprise SOURCE database the platform connects to and reads.
    source_database_url: str = f"sqlite:///{(DATA_DIR / 'source_hr_finance.db').as_posix()}"

    # Where git-backed OKF bundles are materialized on disk.
    bundles_dir: str = str(BUNDLES_DIR)

    # --- LLM (concept authoring, Talk-to-Data, document extraction) ---
    llm_provider: str = "auto"  # auto | openai | gemini | off
    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini-2025-08-07"
    # Gemini (secondary / optional).
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",  # HR Copilot (external consumer)
        "http://127.0.0.1:5174",
    ]


@lru_cache
def get_settings() -> Settings:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BUNDLES_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
