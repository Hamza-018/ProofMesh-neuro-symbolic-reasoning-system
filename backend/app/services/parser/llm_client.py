"""
llm_client.py — LLM API abstraction layer.

Supports OpenAI (default). Provider is configurable via environment variables.
This is the ONLY file that imports openai / anthropic.

Usage:
    client = LLMClient()
    response = await client.complete(system_prompt, user_prompt)
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMClientError(Exception):
    """Raised when the LLM call fails in a non-recoverable way."""
    pass


class LLMClient:
    """Thin wrapper around the configured LLM provider."""

    def __init__(self):
        self.settings = get_settings()
        self._client = None
        self._provider: str = self.settings.llm_provider.lower()
        # Lazy init: client is created on first use, not at import time

    def _ensure_client(self):
        """Initialize the actual API client on first use."""
        if self._client is not None:
            return
        if self._provider in ("openai", "groq"):
            try:
                from openai import AsyncOpenAI
                key = self.settings.openai_api_key
                base_url = self.settings.openai_base_url
                if key and key.startswith("gsk_") and not base_url:
                    base_url = "https://api.groq.com/openai/v1"
                
                self._client = AsyncOpenAI(api_key=key, base_url=base_url)
            except ImportError:
                raise LLMClientError("openai package not installed. Run: pip install openai")
        elif self._provider == "anthropic":
            try:
                import anthropic
                self._client = anthropic.AsyncAnthropic(api_key=self.settings.anthropic_api_key)
            except ImportError:
                raise LLMClientError("anthropic package not installed. Run: pip install anthropic")
        else:
            raise LLMClientError(f"Unsupported LLM provider: {self._provider!r}")

    def _get_model_name(self) -> str:
        """Resolve model name taking provider into account."""
        key = self.settings.openai_api_key or ""
        if self.settings.llm_model and self.settings.llm_model != "gpt-4o-mini":
            return self.settings.llm_model
        if self._provider == "groq" or key.startswith("gsk_"):
            return "llama-3.1-8b-instant"
        return self.settings.llm_model

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        """
        Call the LLM and return the raw text response.

        Uses temperature=0.0 for deterministic structured output.

        Raises:
            LLMClientError: on API failures.
        """
        self._ensure_client()
        for attempt in range(4):
            try:
                if self._provider in ("openai", "groq"):
                    response = await self._client.chat.completions.create(
                        model=self._get_model_name(),
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
                        max_tokens=max_tokens,
                        response_format={"type": "json_object"},
                    )
                    return response.choices[0].message.content

                elif self._provider == "anthropic":
                    import anthropic
                    response = await self._client.messages.create(
                        model=self.settings.llm_model,
                        max_tokens=max_tokens,
                        system=system_prompt,
                        messages=[{"role": "user", "content": user_prompt}],
                        temperature=temperature,
                    )
                    return response.content[0].text

            except Exception as e:
                err_str = str(e)
                if "429" in err_str and attempt < 3:
                    wait_s = 3.0 * (attempt + 1)
                    logger.warning(f"Rate limit 429 encountered. Backing off for {wait_s:.1f}s (attempt {attempt + 1}/4)...")
                    await asyncio.sleep(wait_s)
                    continue

                # Detect auth errors and give a clear, actionable message
                if "401" in err_str or "invalid_api_key" in err_str or "Incorrect API key" in err_str:
                    raise LLMClientError(
                        "OpenAI API key is missing or invalid. "
                        "Edit backend/.env and set OPENAI_API_KEY=sk-... with your real key, "
                        "then restart the backend. "
                        "Get a key at https://platform.openai.com/api-keys"
                    ) from e
                logger.error(f"LLM API call failed: {e}")
                raise LLMClientError(f"LLM API call failed: {e}") from e

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict | list:
        """Call LLM and parse JSON response. Raises LLMClientError on parse failure."""
        raw = await self.complete(system_prompt, user_prompt, temperature, max_tokens)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error(f"LLM returned invalid JSON: {raw[:500]}")
            raise LLMClientError(f"LLM returned invalid JSON: {e}. Response: {raw[:200]}") from e
