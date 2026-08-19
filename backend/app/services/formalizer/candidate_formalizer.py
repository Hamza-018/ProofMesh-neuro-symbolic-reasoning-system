"""
services/formalizer/candidate_formalizer.py — Multi-candidate generation and consensus evaluation.

Research Principle:
Do NOT treat majority agreement between LLM candidates as proof of correctness.
Consensus serves solely as an uncertainty signal. Z3 remains the authoritative logical verifier.
"""

from __future__ import annotations

import logging
from typing import List, Optional, Tuple

from app.models.argument import (
    CandidateResponse,
    CandidateAgreementStatus,
)
from app.services.formalizer.logic_ast import (
    LogicNode,
    node_from_dict,
    logic_node_to_str,
)
from app.services.formalizer.logic_formalizer import (
    FormalizedStatement,
    FormalizationResult,
    LogicFormalizer,
)
from app.services.verifier.z3_verifier import (
    verify_argument,
    VerificationStatus,
)
from app.services.parser.llm_client import LLMClient

logger = logging.getLogger(__name__)


def _compute_structural_similarity(cand1: FormalizationResult, cand2: FormalizationResult) -> float:
    """
    Compute structural similarity between two formalizations based on atom and string overlap.
    """
    atoms1 = set(cand1.all_atoms)
    atoms2 = set(cand2.all_atoms)
    if not atoms1 and not atoms2:
        return 1.0
    jaccard_atoms = len(atoms1 & atoms2) / max(len(atoms1 | atoms2), 1)

    s1 = " ".join([p.formal_str for p in cand1.formalized_premises if p.is_valid()] + [cand1.formalized_conclusion.formal_str if cand1.formalized_conclusion else ""])
    s2 = " ".join([p.formal_str for p in cand2.formalized_premises if p.is_valid()] + [cand2.formalized_conclusion.formal_str if cand2.formalized_conclusion else ""])
    str_exact = 1.0 if s1 == s2 else 0.5

    return round(0.5 * jaccard_atoms + 0.5 * str_exact, 3)


class CandidateFormalizer:
    """Generates multiple candidate formalizations to measure structural consensus."""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        formalizer: Optional[LogicFormalizer] = None,
        n_candidates: int = 3,
    ):
        self._llm = llm_client or LLMClient()
        self._formalizer = formalizer or LogicFormalizer(llm_client=self._llm)
        self._n_candidates = n_candidates

    async def generate_candidates(
        self,
        premises: List[str],
        conclusion: str,
        num_candidates: Optional[int] = None,
        temperatures: Optional[List[float]] = None,
        timeout_ms: int = 5000,
    ) -> Tuple[List[CandidateResponse], CandidateAgreementStatus, FormalizationResult]:
        """
        Generate candidate formalizations, evaluate with Z3, and assess agreement.
        Returns (candidate_responses, agreement_status, primary_formalization).
        """
        n_cands = num_candidates or self._n_candidates
        temps = temperatures or [0.0, 0.3, 0.5][:n_cands]
        candidate_results: List[FormalizationResult] = []
        candidate_responses: List[CandidateResponse] = []

        primary_formalization: Optional[FormalizationResult] = None

        for idx, temp in enumerate(temps, start=1):
            try:
                form_result = await self._formalizer.formalize(premises, conclusion)
            except Exception as e:
                logger.warning(f"Candidate {idx} formalization failed: {e}")
                candidate_responses.append(CandidateResponse(
                    candidate_id=idx,
                    formal_premises=[],
                    formal_conclusion="",
                    syntax_valid=False,
                    z3_result="PARSING_ERROR",
                    counterexample=None,
                    structural_similarity=0.0,
                ))
                continue

            candidate_results.append(form_result)
            if primary_formalization is None:
                primary_formalization = form_result

            # Evaluate with Z3
            premise_nodes = form_result.get_premise_nodes()
            conclusion_node = form_result.get_conclusion_node()
            syntax_valid = bool(premise_nodes and conclusion_node is not None)

            if syntax_valid:
                v_res = verify_argument(premise_nodes, conclusion_node, timeout_ms=timeout_ms)
                z3_status = v_res.status.value
                ce = v_res.counterexample.assignments if v_res.counterexample else None
            else:
                z3_status = "SYNTAX_INVALID"
                ce = None

            candidate_responses.append(CandidateResponse(
                candidate_id=idx,
                formal_premises=[p.formal_str for p in form_result.formalized_premises if p.is_valid()],
                formal_conclusion=form_result.formalized_conclusion.formal_str if form_result.formalized_conclusion and form_result.formalized_conclusion.is_valid() else "",
                syntax_valid=syntax_valid,
                z3_result=z3_status,
                counterexample=ce,
                structural_similarity=1.0,  # updated below
            ))

        if not candidate_results or primary_formalization is None:
            # Fallback if all candidates failed
            fallback = FormalizationResult(
                formalized_premises=[],
                formalized_conclusion=FormalizedStatement(
                    natural_language=conclusion,
                    formal_node=None,
                    formal_str="",
                    atoms_used=[],
                    confidence=0.0,
                    parse_error="All candidates failed",
                ),
                all_atoms=[],
                success=False,
                failed_count=len(premises) + 1,
            )
            return candidate_responses, CandidateAgreementStatus.FORMALIZATION_FAILURE, fallback

        # Calculate structural similarity relative to candidate 1
        prim = candidate_results[0]
        for i, resp in enumerate(candidate_responses):
            if i < len(candidate_results):
                resp.structural_similarity = _compute_structural_similarity(prim, candidate_results[i])

        # Assess agreement status
        valid_z3_results = [r.z3_result for r in candidate_responses if r.syntax_valid]
        if not valid_z3_results:
            agreement = CandidateAgreementStatus.FORMALIZATION_FAILURE
        elif len(set(valid_z3_results)) == 1 and len(valid_z3_results) == len(candidate_responses):
            agreement = CandidateAgreementStatus.AGREEMENT
        elif len(set(valid_z3_results)) > 1:
            agreement = CandidateAgreementStatus.DISAGREEMENT
        else:
            agreement = CandidateAgreementStatus.AMBIGUOUS

        return candidate_responses, agreement, primary_formalization
