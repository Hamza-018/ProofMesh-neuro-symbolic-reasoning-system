"""
explanation_generator.py — LLM-based human-readable explanation generator.

The LLM is given the Z3 verification result and is instructed
to explain it clearly. The LLM does NOT re-verify; it only explains.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

from app.services.parser.llm_client import LLMClient, LLMClientError
from app.services.parser.prompts import EXPLANATION_SYSTEM, EXPLANATION_USER
from app.services.verifier.z3_verifier import VerificationStatus

logger = logging.getLogger(__name__)


@dataclass
class Explanation:
    explanation: str
    rule_applied: str
    key_insight: str
    confidence: float


class ExplanationGenerator:
    """
    Generates human-readable explanations of verification results.
    Uses LLM with the Z3 result as authoritative ground truth.
    """

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()

    async def explain(
        self,
        argument_text: str,
        premises_text: List[str],
        conclusion_text: str,
        formal_premises: List[str],
        formal_conclusion: str,
        verification_status: VerificationStatus,
        counterexample: Optional[dict] = None,
        fallacies: Optional[List[str]] = None,
    ) -> Explanation:
        """
        Generate a human-readable explanation for the verification result.
        """
        counterexample_text = ""
        if counterexample:
            pairs = [f"{k}={v}" for k, v in counterexample.items()]
            counterexample_text = (
                f"Counterexample (makes premises true, conclusion false): "
                + ", ".join(pairs)
            )

        fallacies_text = (
            ", ".join(fallacies) if fallacies else "None detected"
        )

        user_prompt = EXPLANATION_USER.format(
            argument_text=argument_text,
            premises_text="\n".join(f"  - {p}" for p in premises_text),
            conclusion_text=conclusion_text,
            formal_premises="\n".join(f"  - {p}" for p in formal_premises),
            formal_conclusion=formal_conclusion,
            verification_status=verification_status.value,
            counterexample_text=counterexample_text,
            fallacies_text=fallacies_text,
        )

        try:
            result = await self._llm.complete_json(
                system_prompt=EXPLANATION_SYSTEM,
                user_prompt=user_prompt,
                temperature=0.1,
                max_tokens=1024,
            )
            return Explanation(
                explanation=result.get("explanation", "No explanation available."),
                rule_applied=result.get("rule_applied", "none"),
                key_insight=result.get("key_insight", ""),
                confidence=float(result.get("confidence", 0.7)),
            )
        except LLMClientError as e:
            logger.warning(f"Explanation generation failed: {e}")
            # Fallback explanations (LLM-independent)
            return self._fallback_explanation(verification_status, counterexample)

    def _fallback_explanation(
        self,
        status: VerificationStatus,
        counterexample: Optional[dict],
    ) -> Explanation:
        """Deterministic fallback when LLM is unavailable."""
        if status == VerificationStatus.VALID:
            return Explanation(
                explanation=(
                    "The conclusion is logically entailed by the premises. "
                    "Z3 verified that there is no interpretation in which all "
                    "premises are true and the conclusion is false."
                ),
                rule_applied="formal_entailment",
                key_insight="The conclusion necessarily follows from the premises.",
                confidence=1.0,
            )
        elif status == VerificationStatus.INVALID:
            ce_str = ""
            if counterexample:
                ce_str = f" Counterexample: {', '.join(f'{k}={v}' for k,v in counterexample.items())}."
            return Explanation(
                explanation=(
                    f"The conclusion does NOT necessarily follow from the premises.{ce_str} "
                    "Z3 found an interpretation where the premises are all true "
                    "but the conclusion is false."
                ),
                rule_applied="none",
                key_insight="The premises do not logically guarantee the conclusion.",
                confidence=1.0,
            )
        elif status == VerificationStatus.CONTRADICTORY_PREMISES:
            return Explanation(
                explanation=(
                    "The premises are mutually contradictory: they cannot all be true "
                    "simultaneously. Any conclusion follows from contradictory premises "
                    "(ex falso quodlibet), so the argument is logically unsound."
                ),
                rule_applied="ex_falso_quodlibet",
                key_insight="Contradictory premises make the argument vacuously valid but unsound.",
                confidence=1.0,
            )
        else:
            return Explanation(
                explanation=f"Verification status: {status.value}. Unable to generate detailed explanation.",
                rule_applied="none",
                key_insight="",
                confidence=0.5,
            )
