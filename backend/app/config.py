"""
config.py — Application configuration via Pydantic Settings.

All configuration is loaded from environment variables or a .env file.

The .env file is resolved relative to this file's location (backend/app/config.py),
so it is always found at backend/.env regardless of the working directory
from which the process was started (e.g. uvicorn launched from the repo root).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

# Absolute path to backend/.env — never depends on cwd
_BACKEND_DIR = Path(__file__).resolve().parent.parent   # .../backend/
_ENV_FILE = str(_BACKEND_DIR / ".env")

# Known placeholder values that must not reach the OpenAI client
_PLACEHOLDER_PREFIXES = ("sk-placeholder", "CHANGE_ME", "your-key-here", "sk-test")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM Provider ---
    llm_provider: str = "openai"             # "openai" | "anthropic" | "groq"
    llm_model: str = "gpt-4o-mini"           # e.g. gpt-4o-mini or llama-3.3-70b-versatile
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None    # e.g. https://api.groq.com/openai/v1
    anthropic_api_key: Optional[str] = None

    # --- Database ---
    database_url: str = "sqlite+aiosqlite:///./proofmesh.db"

    # --- Application ---
    app_name: str = "ProofMesh"
    debug: bool = False
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- Z3 ---
    z3_timeout_ms: int = 5000

    # --- Evaluation ---
    dataset_path: str = "../../experiments/datasets/argument_dataset.json"
    results_path: str = "../../experiments/results"

    @property
    def key_is_set(self) -> bool:
        """
        Return True only when OPENAI_API_KEY is present and not a placeholder.
        NEVER reads or exposes the actual key value externally.
        """
        key = self.openai_api_key
        if not key:
            return False
        for bad in _PLACEHOLDER_PREFIXES:
            if key.startswith(bad):
                return False
        return True

    @property
    def env_file_path(self) -> str:
        """Absolute path of the .env file that was loaded."""
        return _ENV_FILE


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

