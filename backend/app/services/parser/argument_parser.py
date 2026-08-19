"""
argument_parser.py — LLM-based argument segmentation.

Responsibilities:
    1. Send the natural-language argument to the LLM.
    2. Receive a structured JSON decomposition.
    3. Return a ParsedArgument with premises + conclusion.

This module is ONLY responsible for natural-language understanding.
It does NOT perform any formal logic operations.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import List, Optional

from app.services.parser.llm_client import LLMClient, LLMClientError
from app.services.parser.prompts import (
    ARGUMENT_PARSE_SYSTEM,
    ARGUMENT_PARSE_USER,
)

logger = logging.getLogger(__name__)


@dataclass
class ParsedStatement:
    text: str
    index: int


@dataclass
class ParsedArgument:
    premises: List[ParsedStatement]
    conclusion: ParsedStatement
    argument_type: str
    confidence: float
    notes: str = ""
    raw_llm_response: str = ""


class ArgumentParseError(Exception):
    pass


class ArgumentParser:
    """
    Uses LLM to decompose a natural-language argument into
    premises and a conclusion.
    """

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()

    async def parse(self, argument_text: str) -> ParsedArgument:
        """
        Parse a natural-language argument into premises and conclusion.

        Args:
            argument_text: The raw argument as free-form text.

        Returns:
            ParsedArgument with structured premises and conclusion.

        Raises:
            ArgumentParseError: if the LLM call fails or returns invalid data.
        """
        argument_text = argument_text.strip()
        if not argument_text:
            raise ArgumentParseError("Empty argument text provided.")

        user_prompt = ARGUMENT_PARSE_USER.format(argument_text=argument_text)

        try:
            result = await self._llm.complete_json(
                system_prompt=ARGUMENT_PARSE_SYSTEM,
                user_prompt=user_prompt,
                temperature=0.0,
                max_tokens=1024,
            )
        except LLMClientError as e:
            raise ArgumentParseError(f"LLM parsing failed: {e}") from e

        # Validate structure
        try:
            premises_raw = result.get("premises", [])
            conclusion_raw = result.get("conclusion", {})

            if not premises_raw:
                raise ArgumentParseError("LLM returned no premises.")
            if not conclusion_raw or not conclusion_raw.get("text"):
                raise ArgumentParseError("LLM returned no conclusion.")

            premises = [
                ParsedStatement(
                    text=p["text"].strip(),
                    index=p.get("index", i),
                )
                for i, p in enumerate(premises_raw)
            ]

            conclusion = ParsedStatement(
                text=conclusion_raw["text"].strip(),
                index=conclusion_raw.get("index", len(premises)),
            )

            return ParsedArgument(
                premises=premises,
                conclusion=conclusion,
                argument_type=result.get("argument_type", "other"),
                confidence=float(result.get("confidence", 0.5)),
                notes=result.get("notes", ""),
                raw_llm_response=json.dumps(result),
            )

        except (KeyError, TypeError, ValueError) as e:
            raise ArgumentParseError(
                f"LLM returned unexpected structure: {e}. Response: {result}"
            ) from e
