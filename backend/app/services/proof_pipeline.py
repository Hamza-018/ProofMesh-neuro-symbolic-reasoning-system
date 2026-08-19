"""
services/proof_pipeline.py — Central orchestration pipeline.

This is the main service that wires together all components:

    1. ArgumentParser  → premises + conclusion text
    2. LogicFormalizer / CandidateFormalizer → LogicNode AST for each statement
    3. Z3Verifier      → VALID / INVALID / CONTRADICTORY
    4. CounterexampleGuidedCorrector → Selective semantic faithfulness + repair (optional)
    5. StepVerifier    → per-step analysis
    6. FallacyDetector → structural fallacy patterns
    7. ExplanationGenerator → human-readable explanation
    8. GraphBuilder    → React Flow node/edge data

The LLM is used in steps 1, 2, 4, and 7.
Z3 is the authoritative source of truth for logical validity (steps 3 & 4).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.services.parser.argument_parser import ArgumentParser, ArgumentParseError
from app.services.formalizer.logic_formalizer import LogicFormalizer, FormalizationError
from app.services.formalizer.candidate_formalizer import CandidateFormalizer
from app.services.correction.counterexample_guided_corrector import CounterexampleGuidedCorrector
from app.services.verifier.z3_verifier import (
    verify_argument,
    VerificationStatus,
    VerificationResult,
)
from app.services.verifier.step_verifier import verify_steps, StepStatus
from app.services.fallacy.fallacy_detector import detect_fallacies
from app.services.explainer.explanation_generator import ExplanationGenerator
from app.models.argument import (
    VerifyResponse,
    PremiseResponse,
    ConclusionResponse,
    ProofStepResponse,
    FallacyResponse,
    ExplanationResponse,
    VerificationDetailResponse,
    CounterExampleResponse,
    CorrectionTrace,
    CandidateResponse,
    CandidateAgreementStatus,
    VerificationStatus as APIVerificationStatus,
)
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_graph(
    premises: List[PremiseResponse],
    conclusion: ConclusionResponse,
    proof_steps: List[ProofStepResponse],
    verification_status: str,
) -> tuple[List[Dict], List[Dict]]:
    """
    Build React Flow compatible node/edge data for the proof graph.
    """
    nodes = []
    edges = []

    STATUS_COLORS = {
        "VALID_PREMISE": "#3b82f6",
        "ENTAILED": "#22c55e",
        "NOT_ENTAILED": "#ef4444",
        "CONTRADICTION": "#dc2626",
        "CIRCULAR": "#f59e0b",
        "TAUTOLOGY": "#8b5cf6",
        "UNSUPPORTED": "#6b7280",
        "ERROR": "#6b7280",
    }

    x_start = 80
    x_gap = 320
    y_premise = 0

    for i, p in enumerate(premises):
        node_id = f"premise-{i}"
        color = STATUS_COLORS.get(
            proof_steps[i].status if i < len(proof_steps) else "VALID_PREMISE",
            "#3b82f6"
        )
        nodes.append({
            "id": node_id,
            "type": "premiseNode",
            "position": {"x": x_start + i * x_gap, "y": y_premise + (i % 2) * 10},
            "data": {
                "label": p.text,
                "formalRepr": p.formal_repr,
                "status": proof_steps[i].status if i < len(proof_steps) else "VALID_PREMISE",
                "color": color,
                "nodeKind": "premise",
                "index": i + 1,
            },
        })

    inf_color = (
        "#22c55e" if verification_status == "VALID"
        else "#ef4444" if verification_status == "INVALID"
        else "#f59e0b" if verification_status == "CONTRADICTORY_PREMISES"
        else "#6b7280"
    )
    inf_x = (x_start + max(len(premises) - 1, 0) * x_gap) / 2
    nodes.append({
        "id": "inference",
        "type": "inferenceNode",
        "position": {"x": inf_x, "y": 120},
        "data": {
            "label": "Z3 Verification",
            "status": verification_status,
            "color": inf_color,
            "nodeKind": "inference",
        },
    })

    for i in range(len(premises)):
        edges.append({
            "id": f"e-premise-{i}-inference",
            "source": f"premise-{i}",
            "target": "inference",
            "animated": True,
            "style": {"stroke": "#94a3b8", "strokeWidth": 2},
            "label": "supports",
        })

    conc_color = (
        "#22c55e" if verification_status == "VALID"
        else "#ef4444"
    )
    nodes.append({
        "id": "conclusion",
        "type": "conclusionNode",
        "position": {"x": inf_x, "y": 240},
        "data": {
            "label": conclusion.text,
            "formalRepr": conclusion.formal_repr,
            "status": "ENTAILED" if verification_status == "VALID" else "NOT_ENTAILED",
            "color": conc_color,
            "nodeKind": "conclusion",
        },
    })

    edges.append({
        "id": "e-inference-conclusion",
        "source": "inference",
        "target": "conclusion",
        "animated": True,
        "style": {
            "stroke": conc_color,
            "strokeWidth": 3,
        },
        "label": "∴" if verification_status == "VALID" else "✗ not entailed",
    })

    return nodes, edges


class ProofPipeline:
    """
    Orchestrates the full neuro-symbolic verification pipeline.
    """

    def __init__(self):
        self._parser = ArgumentParser()
        self._formalizer = LogicFormalizer()
        self._candidate_formalizer = CandidateFormalizer()
        self._corrector = CounterexampleGuidedCorrector()
        self._explainer = ExplanationGenerator()

    async def verify(
        self,
        argument: str,
        include_explanation: bool = True,
        timeout_ms: int = 5000,
        enable_correction: bool = False,
        enable_candidates: bool = False,
    ) -> VerifyResponse:
        """
        Run the complete pipeline on a natural-language argument.
        """
        argument = argument.strip()
        logger.info(f"Starting verification for argument ({len(argument)} chars)")

        # ==================================================================
        # STEP 1: LLM Argument Parsing
        # ==================================================================
        try:
            parsed = await self._parser.parse(argument)
        except ArgumentParseError as e:
            logger.error(f"Argument parsing failed: {e}")
            return self._error_response(
                argument=argument,
                error=str(e),
                status=APIVerificationStatus.PARSING_ERROR,
            )

        premise_texts = [p.text for p in parsed.premises]
        conclusion_text = parsed.conclusion.text

        # ==================================================================
        # STEP 2: Formalization (Single or Multi-candidate)
        # ==================================================================
        candidate_responses: Optional[List[CandidateResponse]] = None
        candidate_agreement: Optional[CandidateAgreementStatus] = None

        if enable_candidates:
            try:
                candidate_responses, candidate_agreement, formalization = (
                    await self._candidate_formalizer.generate_candidates(
                        premises=premise_texts,
                        conclusion=conclusion_text,
                        timeout_ms=timeout_ms,
                    )
                )
            except Exception as e:
                logger.warning(f"Candidate generation failed: {e}, falling back to single formalization")
                formalization = await self._formalizer.formalize(premise_texts, conclusion_text)
        else:
            try:
                formalization = await self._formalizer.formalize(premise_texts, conclusion_text)
            except FormalizationError as e:
                logger.error(f"Formalization failed: {e}")
                return self._error_response(
                    argument=argument,
                    error=str(e),
                    status=APIVerificationStatus.PARSING_ERROR,
                    parsed_premises=premise_texts,
                    parsed_conclusion=conclusion_text,
                    parse_confidence=parsed.confidence,
                    argument_type=parsed.argument_type,
                )

        premise_nodes = formalization.get_premise_nodes()
        conclusion_node = formalization.get_conclusion_node()

        # Build premise responses
        premise_responses: List[PremiseResponse] = []
        for i, fp in enumerate(formalization.formalized_premises):
            premise_responses.append(PremiseResponse(
                text=fp.natural_language,
                index=i,
                formal_repr=fp.formal_str if fp.is_valid() else None,
                atoms_used=fp.atoms_used,
                confidence=fp.confidence,
                parse_error=fp.parse_error,
            ))

        fc = formalization.formalized_conclusion
        conclusion_response = ConclusionResponse(
            text=fc.natural_language,
            formal_repr=fc.formal_str if fc.is_valid() else None,
            atoms_used=fc.atoms_used,
            confidence=fc.confidence,
            parse_error=fc.parse_error,
        )

        if not premise_nodes or conclusion_node is None:
            return VerifyResponse(
                argument=argument,
                parse_confidence=parsed.confidence,
                argument_type=parsed.argument_type,
                parse_notes=parsed.notes,
                premises=premise_responses,
                conclusion=conclusion_response,
                verification=VerificationDetailResponse(
                    status=APIVerificationStatus.PARSING_ERROR,
                    is_valid=False,
                    premises_satisfiable=False,
                    elapsed_ms=0.0,
                    error_message="Formalization failed for one or more statements.",
                ),
                proof_steps=[],
                fallacies=[],
                formalization_success=False,
                formalization_failed_count=formalization.failed_count,
                all_atoms=formalization.all_atoms,
                graph_nodes=[],
                graph_edges=[],
                candidates=candidate_responses,
                candidate_agreement=candidate_agreement,
            )

        # ==================================================================
        # STEP 3: Z3 Symbolic Verification
        # ==================================================================
        z3_result: VerificationResult = verify_argument(
            premises=premise_nodes,
            conclusion=conclusion_node,
            timeout_ms=timeout_ms,
        )

        # ==================================================================
        # STEP 4: Optional Counterexample-Guided Correction
        # ==================================================================
        correction_trace: Optional[CorrectionTrace] = None
        if enable_correction:
            try:
                formalization, z3_result, correction_trace = (
                    await self._corrector.verify_with_selective_correction(
                        premise_texts=premise_texts,
                        conclusion_text=conclusion_text,
                        initial_formalization=formalization,
                        initial_verification=z3_result,
                        timeout_ms=timeout_ms,
                    )
                )
                # Refresh nodes if corrected
                premise_nodes = formalization.get_premise_nodes()
                conclusion_node = formalization.get_conclusion_node()
                premise_responses = [
                    PremiseResponse(
                        text=fp.natural_language,
                        index=i,
                        formal_repr=fp.formal_str if fp.is_valid() else None,
                        atoms_used=fp.atoms_used,
                        confidence=fp.confidence,
                        parse_error=fp.parse_error,
                    )
                    for i, fp in enumerate(formalization.formalized_premises)
                ]
                fc = formalization.formalized_conclusion
                conclusion_response = ConclusionResponse(
                    text=fc.natural_language,
                    formal_repr=fc.formal_str if fc.is_valid() else None,
                    atoms_used=fc.atoms_used,
                    confidence=fc.confidence,
                    parse_error=fc.parse_error,
                )
            except Exception as e:
                logger.error(f"Correction process failed: {e}")

        # Map internal status to API status
        api_status = APIVerificationStatus(z3_result.status.value)

        counterexample_response = None
        if z3_result.counterexample:
            counterexample_response = CounterExampleResponse(
                assignments=z3_result.counterexample.assignments,
                readable=z3_result.counterexample.to_readable(),
            )

        verification_response = VerificationDetailResponse(
            status=api_status,
            is_valid=z3_result.is_valid,
            premises_satisfiable=z3_result.premises_satisfiable,
            counterexample=counterexample_response,
            elapsed_ms=z3_result.elapsed_ms,
            z3_result_raw=z3_result.z3_result_raw,
            error_message=z3_result.error_message,
        )

        # ==================================================================
        # STEP 5: Step-Level Verification
        # ==================================================================
        step_objects = verify_steps(
            premise_nodes=premise_nodes,
            conclusion_node=conclusion_node,
            premise_texts=premise_texts,
            conclusion_text=conclusion_text,
            timeout_ms=timeout_ms,
        )
        proof_steps = [
            ProofStepResponse(**s.to_dict()) for s in step_objects
        ]

        # ==================================================================
        # STEP 6: Fallacy Detection (deterministic, no LLM/Z3)
        # ==================================================================
        contradictory = z3_result.status == VerificationStatus.CONTRADICTORY_PREMISES
        fallacy_objects = detect_fallacies(
            premises=premise_nodes,
            conclusion=conclusion_node,
            premises_contradictory=contradictory,
        )
        fallacy_responses = [
            FallacyResponse(**f.to_dict()) for f in fallacy_objects
        ]

        # ==================================================================
        # STEP 7: Human-Readable Explanation (LLM, optional)
        # ==================================================================
        explanation_response = None
        if include_explanation:
            try:
                expl = await self._explainer.explain(
                    argument_text=argument,
                    premises_text=premise_texts,
                    conclusion_text=conclusion_text,
                    formal_premises=[
                        fp.formal_str for fp in formalization.formalized_premises
                        if fp.is_valid()
                    ],
                    formal_conclusion=fc.formal_str if fc.is_valid() else "",
                    verification_status=z3_result.status,
                    counterexample=(
                        z3_result.counterexample.assignments
                        if z3_result.counterexample else None
                    ),
                    fallacies=[f.fallacy_type for f in fallacy_objects],
                )
                explanation_response = ExplanationResponse(
                    explanation=expl.explanation,
                    rule_applied=expl.rule_applied,
                    key_insight=expl.key_insight,
                    confidence=expl.confidence,
                )
            except Exception as e:
                logger.warning(f"Explanation generation failed: {e}")

        # ==================================================================
        # STEP 8: Build Proof Graph
        # ==================================================================
        graph_nodes, graph_edges = _build_graph(
            premises=premise_responses,
            conclusion=conclusion_response,
            proof_steps=proof_steps,
            verification_status=api_status.value,
        )

        return VerifyResponse(
            argument=argument,
            parse_confidence=parsed.confidence,
            argument_type=parsed.argument_type,
            parse_notes=parsed.notes,
            premises=premise_responses,
            conclusion=conclusion_response,
            verification=verification_response,
            proof_steps=proof_steps,
            fallacies=fallacy_responses,
            explanation=explanation_response,
            formalization_success=formalization.success,
            formalization_failed_count=formalization.failed_count,
            all_atoms=formalization.all_atoms,
            graph_nodes=graph_nodes,
            graph_edges=graph_edges,
            correction_trace=correction_trace,
            candidates=candidate_responses,
            candidate_agreement=candidate_agreement,
        )

    def _error_response(
        self,
        argument: str,
        error: str,
        status: APIVerificationStatus = APIVerificationStatus.PARSING_ERROR,
        parsed_premises: Optional[List[str]] = None,
        parsed_conclusion: Optional[str] = None,
        parse_confidence: float = 0.0,
        argument_type: str = "unknown",
    ) -> VerifyResponse:
        premises = [
            PremiseResponse(text=t, index=i)
            for i, t in enumerate(parsed_premises or [])
        ]
        conclusion = ConclusionResponse(text=parsed_conclusion or "")

        return VerifyResponse(
            argument=argument,
            parse_confidence=parse_confidence,
            argument_type=argument_type,
            premises=premises,
            conclusion=conclusion,
            verification=VerificationDetailResponse(
                status=status,
                is_valid=False,
                premises_satisfiable=False,
                elapsed_ms=0.0,
                error_message=error,
            ),
            proof_steps=[],
            fallacies=[],
            formalization_success=False,
            formalization_failed_count=0,
            all_atoms=[],
            graph_nodes=[],
            graph_edges=[],
        )
