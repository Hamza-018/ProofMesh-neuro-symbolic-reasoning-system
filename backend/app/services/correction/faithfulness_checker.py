"""
services/correction/faithfulness_checker.py — Evaluates if a solver counterexample is semantically faithful.

Critical Research Rule:
A Z3 SAT result does NOT automatically imply that the formalization is wrong.
If an argument is genuinely invalid (e.g. Affirming the Consequent), Z3 will return SAT
with a valid countermodel. We must check if that countermodel represents a real counterexample
to the natural-language argument before triggering any correction.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from app.services.parser.llm_client import LLMClient, LLMClientError

logger = logging.getLogger(__name__)

# Prompt path
_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "experiments" / "prompts"
_FAITHFULNESS_PROMPT_FILE = _PROMPTS_DIR / "faithfulness_check_v1.txt"

_FALLBACK_FAITHFULNESS_PROMPT = """You are an expert formal epistemologist and semanticist.

Task: Evaluate whether a symbolic solver's counterexample is a FAITHFUL critique of the original natural language argument or if it reveals a FORMALIZATION ERROR.

Context:
A symbolic solver (Z3) returned SAT (a countermodel where all formalized premises evaluate to True, but the formalized conclusion evaluates to False).

Input Data:
- Original Natural Language Argument:
  Premises: {premises}
  Conclusion: {conclusion}
- Current Formal Logic Translation:
  Formal Premises: {formal_premises}
  Formal Conclusion: {formal_conclusion}
- Solver-Generated Countermodel:
  Variable Assignments: {countermodel}

Evaluation Protocol:
1. Translate the solver's variable assignments back into the context of the natural language argument.
2. In this specific scenario, do the real-world natural language premises actually hold true while the natural language conclusion is false?
3. If YES: The formalization accurately captures the argument, and the argument itself is GENUINELY INVALID.
4. If NO: The countermodel only works because the formal logic translation misrepresented the English meaning.

Respond ONLY with a JSON object:
{
  "faithfulness": "FAITHFUL" | "NOT_FAITHFUL" | "AMBIGUOUS",
  "reasoning": "<detailed explanation>",
  "suspected_formalization_error": "<description of mistake if NOT_FAITHFUL, else null>"
}
"""


@dataclass
class FaithfulnessResult:
    faithfulness: str  # "FAITHFUL" | "NOT_FAITHFUL" | "AMBIGUOUS"
    reasoning: str
    suspected_formalization_error: Optional[str] = None

    @property
    def is_faithful(self) -> bool:
        return self.faithfulness.upper() == "FAITHFUL"


class FaithfulnessChecker:
    """Evaluates semantic faithfulness of solver counterexamples."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()
        self._prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        if _FAITHFULNESS_PROMPT_FILE.exists():
            try:
                return _FAITHFULNESS_PROMPT_FILE.read_text(encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not load faithfulness prompt file: {e}")
        return _FALLBACK_FAITHFULNESS_PROMPT

    async def check_faithfulness(
        self,
        premises: List[str],
        conclusion: str,
        formal_premises: List[str],
        formal_conclusion: str,
        countermodel: Dict[str, bool],
    ) -> FaithfulnessResult:
        """
        Check whether the solver counterexample reflects a genuine flaw in the argument
        or an error in formalization.
        """
        user_prompt = (
            self._prompt_template
            .replace("{premises}", json.dumps(premises, indent=2))
            .replace("{conclusion}", conclusion)
            .replace("{formal_premises}", json.dumps(formal_premises, indent=2))
            .replace("{formal_conclusion}", formal_conclusion)
            .replace("{countermodel}", json.dumps(countermodel, indent=2))
        )

        system_prompt = (
            "You are a rigorous semantic faithfulness evaluator for neuro-symbolic reasoning. "
            "Always respond strictly with valid JSON conforming to the requested schema."
        )

        try:
            res = await self._llm.complete_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.0,
            )
            faithfulness = str(res.get("faithfulness", "AMBIGUOUS")).upper()
            if faithfulness not in ("FAITHFUL", "NOT_FAITHFUL", "AMBIGUOUS"):
                faithfulness = "AMBIGUOUS"

            return FaithfulnessResult(
                faithfulness=faithfulness,
                reasoning=res.get("reasoning", "No reasoning provided."),
                suspected_formalization_error=res.get("suspected_formalization_error"),
            )
        except LLMClientError as e:
            logger.error(f"Faithfulness check LLM call failed: {e}")
            return FaithfulnessResult(
                faithfulness="AMBIGUOUS",
                reasoning=f"LLM call failed: {str(e)}",
                suspected_formalization_error=None,
            )
        except Exception as e:
            logger.error(f"Unexpected error in faithfulness check: {e}")
            return FaithfulnessResult(
                faithfulness="AMBIGUOUS",
                reasoning=f"Internal error: {str(e)}",
                suspected_formalization_error=None,
            )
