"""
evaluator/baseline.py — LLM-only baselines (Condition A: Direct LLM, Condition B: Structured NL Reasoning).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from app.services.parser.llm_client import LLMClient, LLMClientError

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "experiments" / "prompts"
_LLM_ONLY_FILE = _PROMPTS_DIR / "llm_only_v1.txt"
_STRUCTURED_FILE = _PROMPTS_DIR / "structured_reasoning_v1.txt"


class BaselinePredictor:
    """Condition A: Direct LLM validity prediction without symbolic reasoning or formalization."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()
        self._system_prompt = (
            "You are a precise logical reasoning assistant. "
            "Determine if the natural language argument is logically valid. "
            "Respond strictly in JSON format with keys: 'verdict', 'confidence', 'reasoning_summary'."
        )
        if _LLM_ONLY_FILE.exists():
            try:
                self._system_prompt = _LLM_ONLY_FILE.read_text(encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not read llm_only prompt: {e}")

    async def predict(self, argument_text: str) -> dict:
        """
        Ask the LLM directly: is this argument valid?
        """
        user_prompt = f"Argument to evaluate:\n\n{argument_text.strip()}"

        try:
            result = await self._llm.complete_json(
                system_prompt=self._system_prompt,
                user_prompt=user_prompt,
                temperature=0.0,
                max_tokens=256,
            )
            verdict = str(result.get("verdict", "UNKNOWN")).strip().upper()
            if verdict not in ("VALID", "INVALID"):
                verdict = "UNKNOWN"
            return {
                "verdict": verdict,
                "confidence": float(result.get("confidence", 0.5)),
                "reasoning": result.get("reasoning_summary", result.get("reasoning", "")),
                "error": None,
            }
        except Exception as e:
            logger.error(f"Baseline Condition A failed: {e}")
            return {
                "verdict": "UNKNOWN",
                "confidence": 0.0,
                "reasoning": "",
                "error": str(e),
            }


class StructuredReasoningPredictor:
    """Condition B: LLM with step-by-step natural language deduction (no Z3 solver)."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()
        self._system_prompt = (
            "You are a formal logic and structured reasoning expert. "
            "Deconstruct and analyze the argument step-by-step in natural language. "
            "Respond strictly in JSON format with keys: 'premises', 'conclusion', 'step_by_step_analysis', 'verdict', 'confidence', 'explanation'."
        )
        if _STRUCTURED_FILE.exists():
            try:
                self._system_prompt = _STRUCTURED_FILE.read_text(encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not read structured prompt: {e}")

    async def predict(self, argument_text: str) -> dict:
        """
        Evaluate validity using structured natural-language reasoning.
        """
        user_prompt = f"Argument to analyze:\n\n{argument_text.strip()}"

        try:
            result = await self._llm.complete_json(
                system_prompt=self._system_prompt,
                user_prompt=user_prompt,
                temperature=0.0,
                max_tokens=512,
            )
            verdict = str(result.get("verdict", "UNKNOWN")).strip().upper()
            if verdict not in ("VALID", "INVALID"):
                verdict = "UNKNOWN"
            return {
                "verdict": verdict,
                "confidence": float(result.get("confidence", 0.5)),
                "reasoning": result.get("explanation", ""),
                "steps": result.get("step_by_step_analysis", []),
                "fallacies": result.get("fallacies_identified", []),
                "error": None,
            }
        except Exception as e:
            logger.error(f"Structured Condition B failed: {e}")
            return {
                "verdict": "UNKNOWN",
                "confidence": 0.0,
                "reasoning": "",
                "steps": [],
                "fallacies": [],
                "error": str(e),
            }
