"""
services/correction/counterexample_guided_corrector.py — Selective Counterexample-Guided Formalization Corrector.

Research Architecture:
Natural Language
      ↓
Formalization
      ↓
Z3
      ↓
SAT
      ↓
Counterexample
      ↓
Semantic Faithfulness Check
      ↓
 ┌───────────────┐
 │               │
FAITHFUL      NOT FAITHFUL
 │               │
 ↓               ↓
GENUINE       CORRECT
INVALID       FORMALIZATION (max 2 rounds)
                   ↓
                  Z3
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.models.argument import (
    CorrectionStatus,
    CorrectionTrace,
    CorrectionRound,
)
from app.services.formalizer.logic_ast import (
    LogicNode,
    node_from_dict,
    logic_node_to_str,
    collect_atoms,
)
from app.services.formalizer.logic_formalizer import (
    FormalizedStatement,
    FormalizationResult,
)
from app.services.verifier.z3_verifier import (
    verify_argument,
    VerificationResult,
    VerificationStatus,
)
from app.services.correction.faithfulness_checker import (
    FaithfulnessChecker,
    FaithfulnessResult,
)
from app.services.parser.llm_client import LLMClient, LLMClientError

logger = logging.getLogger(__name__)

# Max correction rounds
MAX_CORRECTION_ROUNDS = 2

# Prompt path
_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "experiments" / "prompts"
_CORRECTION_PROMPT_FILE = _PROMPTS_DIR / "correction_v1.txt"

_FALLBACK_CORRECTION_PROMPT = """You are a neuro-symbolic formal logic repair expert.

Task: Correct an erroneous propositional formalization based on a solver-generated counterexample and semantic faithfulness critique.

Input:
- Natural Language Argument:
  Premises: {premises}
  Conclusion: {conclusion}
- Previous Flawed Formalization:
  Formal Premises: {previous_formal_premises}
  Formal Conclusion: {previous_formal_conclusion}
- Solver Counterexample:
  {countermodel}
- Semantic Critique:
  {critique}

Instructions:
1. Re-analyze the natural language statements carefully.
2. Fix any inverted conditionals, mislabeled atoms, missing connectives, or incorrect scope.
3. Retain identical atomic variable names across statements where referring to the same concept.
4. Output the corrected Abstract Syntax Tree (AST).

Respond ONLY with a JSON object:
{
  "correction_notes": "<concise explanation of what was fixed>",
  "premises": [
    {
      "natural_language": "<original text>",
      "ast": <LogicNode>,
      "confidence": <float 0.0-1.0>
    }
  ],
  "conclusion": {
    "natural_language": "<original text>",
    "ast": <LogicNode>,
    "confidence": <float 0.0-1.0>
  },
  "all_atoms": ["Atom1", "Atom2", ...]
}
"""


class CounterexampleGuidedCorrector:
    """
    Selectively refines formal logic representations using solver-generated counterexamples
    and semantic faithfulness checks.
    """

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        faithfulness_checker: Optional[FaithfulnessChecker] = None,
    ):
        self._llm = llm_client or LLMClient()
        self._checker = faithfulness_checker or FaithfulnessChecker(self._llm)
        self._prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        if _CORRECTION_PROMPT_FILE.exists():
            try:
                return _CORRECTION_PROMPT_FILE.read_text(encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not load correction prompt file: {e}")
        return _FALLBACK_CORRECTION_PROMPT

    async def verify_with_selective_correction(
        self,
        premise_texts: List[str],
        conclusion_text: str,
        initial_formalization: FormalizationResult,
        initial_verification: VerificationResult,
        timeout_ms: int = 5000,
    ) -> Tuple[FormalizationResult, VerificationResult, CorrectionTrace]:
        """
        Execute selective counterexample-guided correction.

        Returns:
            (final_formalization, final_verification, correction_trace)
        """
        initial_status_str = initial_verification.status.value
        initial_counterexample = (
            initial_verification.counterexample.assignments
            if initial_verification.counterexample
            else None
        )

        # 1. If initially VALID (UNSAT) or error, no counterexample exists to critique
        if initial_verification.status != VerificationStatus.INVALID or not initial_counterexample:
            trace = CorrectionTrace(
                correction_triggered=False,
                status=CorrectionStatus.FORMALIZATION_ACCEPTED,
                initial_verdict=initial_status_str,
                initial_counterexample=None,
                faithfulness="NOT_APPLICABLE",
                correction_reason=None,
                rounds=[],
                total_rounds=0,
                final_verdict=initial_status_str,
                final_counterexample=None,
                unnecessary_correction=False,
            )
            return initial_formalization, initial_verification, trace

        # 2. Extract current formal strings
        current_formal_premises = [
            p.formal_str for p in initial_formalization.formalized_premises if p.is_valid()
        ]
        current_formal_conclusion = (
            initial_formalization.formalized_conclusion.formal_str
            if initial_formalization.formalized_conclusion and initial_formalization.formalized_conclusion.is_valid()
            else ""
        )

        # 3. SEMANTIC FAITHFULNESS CHECK
        faithfulness_res = await self._checker.check_faithfulness(
            premises=premise_texts,
            conclusion=conclusion_text,
            formal_premises=current_formal_premises,
            formal_conclusion=current_formal_conclusion,
            countermodel=initial_counterexample,
        )

        # 4. If FAITHFUL -> Genuine invalid argument, do NOT correct
        if faithfulness_res.is_faithful:
            logger.info("Faithfulness check returned FAITHFUL: genuine invalid argument preserved.")
            trace = CorrectionTrace(
                correction_triggered=False,
                status=CorrectionStatus.GENUINE_INVALID,
                initial_verdict=initial_status_str,
                initial_counterexample=initial_counterexample,
                faithfulness="FAITHFUL",
                correction_reason="Countermodel represents a genuine scenario satisfying premises while failing conclusion.",
                rounds=[],
                total_rounds=0,
                final_verdict=initial_status_str,
                final_counterexample=initial_counterexample,
                unnecessary_correction=False,
            )
            return initial_formalization, initial_verification, trace

        # 5. Formalization is SUSPECTED or AMBIGUOUS -> Trigger correction loop
        logger.info(f"Triggering counterexample correction (faithfulness={faithfulness_res.faithfulness})")
        rounds_data: List[CorrectionRound] = []
        current_formalization = initial_formalization
        current_verification = initial_verification
        current_countermodel = initial_counterexample
        critique = faithfulness_res.suspected_formalization_error or faithfulness_res.reasoning

        final_status = CorrectionStatus.FORMALIZATION_SUSPECTED

        for round_idx in range(1, MAX_CORRECTION_ROUNDS + 1):
            round_start = time.perf_counter()
            prev_premises = [p.formal_str for p in current_formalization.formalized_premises if p.is_valid()]
            prev_conclusion = (
                current_formalization.formalized_conclusion.formal_str
                if current_formalization.formalized_conclusion and current_formalization.formalized_conclusion.is_valid()
                else ""
            )

            user_prompt = (
                self._prompt_template
                .replace("{premises}", json.dumps(premise_texts, indent=2))
                .replace("{conclusion}", conclusion_text)
                .replace("{previous_formal_premises}", json.dumps(prev_premises, indent=2))
                .replace("{previous_formal_conclusion}", prev_conclusion)
                .replace("{countermodel}", json.dumps(current_countermodel, indent=2))
                .replace("{critique}", critique)
            )

            system_prompt = (
                "You are an expert formal logic corrector. "
                "Fix the formalization according to the solver counterexample and critique. "
                "Respond strictly with valid JSON conforming to the requested schema."
            )

            try:
                raw_response = await self._llm.complete_json(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=0.0,
                )
            except Exception as e:
                logger.error(f"Correction round {round_idx} failed: {e}")
                round_elapsed = (time.perf_counter() - round_start) * 1000
                rounds_data.append(CorrectionRound(
                    round_num=round_idx,
                    counterexample=current_countermodel,
                    faithfulness_judgment=faithfulness_res.faithfulness,
                    critique=critique,
                    corrected_premises=[],
                    corrected_conclusion=None,
                    z3_status="CORRECTION_ERROR",
                    elapsed_ms=round_elapsed,
                ))
                final_status = CorrectionStatus.FORMALIZATION_FAILED
                break

            # Parse corrected AST
            corrected_premises_resp = raw_response.get("premises", [])
            corrected_conclusion_resp = raw_response.get("conclusion", {})

            new_formalized_premises = []
            for item in corrected_premises_resp:
                ast_dict = item.get("ast", {})
                node = node_from_dict(ast_dict)
                fs = FormalizedStatement(
                    natural_language=item.get("natural_language", ""),
                    formal_node=node,
                    formal_str=logic_node_to_str(node) if node else "",
                    atoms_used=list(collect_atoms(node)) if node else [],
                    confidence=float(item.get("confidence", 0.9)),
                    parse_error=None if node else "Invalid AST dictionary",
                )
                new_formalized_premises.append(fs)

            conc_ast_dict = corrected_conclusion_resp.get("ast", {})
            conc_node = node_from_dict(conc_ast_dict)
            new_formalized_conclusion = FormalizedStatement(
                natural_language=corrected_conclusion_resp.get("natural_language", conclusion_text),
                formal_node=conc_node,
                formal_str=logic_node_to_str(conc_node) if conc_node else "",
                atoms_used=list(collect_atoms(conc_node)) if conc_node else [],
                confidence=float(corrected_conclusion_resp.get("confidence", 0.9)),
                parse_error=None if conc_node else "Invalid conclusion AST",
            )

            all_atoms = list(set(
                [a for p in new_formalized_premises for a in p.atoms_used] +
                new_formalized_conclusion.atoms_used
            ))

            corrected_formalization = FormalizationResult(
                formalized_premises=new_formalized_premises,
                formalized_conclusion=new_formalized_conclusion,
                all_atoms=all_atoms,
                success=all(p.is_valid() for p in new_formalized_premises) and new_formalized_conclusion.is_valid(),
                failed_count=sum(1 for p in new_formalized_premises if not p.is_valid()) + (0 if new_formalized_conclusion.is_valid() else 1),
            )

            premise_nodes = corrected_formalization.get_premise_nodes()
            conclusion_node = corrected_formalization.get_conclusion_node()

            if not premise_nodes or conclusion_node is None:
                round_elapsed = (time.perf_counter() - round_start) * 1000
                rounds_data.append(CorrectionRound(
                    round_num=round_idx,
                    counterexample=current_countermodel,
                    faithfulness_judgment=faithfulness_res.faithfulness,
                    critique=critique,
                    corrected_premises=[],
                    corrected_conclusion=None,
                    z3_status="PARSING_ERROR",
                    elapsed_ms=round_elapsed,
                ))
                final_status = CorrectionStatus.FORMALIZATION_FAILED
                break

            # Re-verify with Z3
            new_verification = verify_argument(
                premises=premise_nodes,
                conclusion=conclusion_node,
                timeout_ms=timeout_ms,
            )

            round_elapsed = (time.perf_counter() - round_start) * 1000
            new_countermodel = (
                new_verification.counterexample.assignments
                if new_verification.counterexample
                else None
            )

            rounds_data.append(CorrectionRound(
                round_num=round_idx,
                counterexample=current_countermodel,
                faithfulness_judgment=faithfulness_res.faithfulness,
                critique=critique,
                corrected_premises=[p.formal_str for p in new_formalized_premises if p.is_valid()],
                corrected_conclusion=new_formalized_conclusion.formal_str,
                z3_status=new_verification.status.value,
                elapsed_ms=round_elapsed,
            ))

            current_formalization = corrected_formalization
            current_verification = new_verification
            current_countermodel = new_countermodel

            # Check if corrected formalization solved the entailment
            if new_verification.status == VerificationStatus.VALID:
                final_status = CorrectionStatus.FORMALIZATION_CORRECTED
                break
            else:
                critique = "Previous correction still resulted in SAT countermodel. Check atomic bindings and conditional direction."

        if final_status == CorrectionStatus.FORMALIZATION_SUSPECTED and len(rounds_data) >= MAX_CORRECTION_ROUNDS:
            final_status = CorrectionStatus.MAX_ROUNDS_REACHED

        trace = CorrectionTrace(
            correction_triggered=True,
            status=final_status,
            initial_verdict=initial_status_str,
            initial_counterexample=initial_counterexample,
            faithfulness=faithfulness_res.faithfulness,
            correction_reason=faithfulness_res.reasoning,
            rounds=rounds_data,
            total_rounds=len(rounds_data),
            final_verdict=current_verification.status.value,
            final_counterexample=current_countermodel,
            unnecessary_correction=(initial_status_str == current_verification.status.value and final_status == CorrectionStatus.MAX_ROUNDS_REACHED),
        )

        return current_formalization, current_verification, trace

    # Alias for succinct invocation
    correct = verify_with_selective_correction
