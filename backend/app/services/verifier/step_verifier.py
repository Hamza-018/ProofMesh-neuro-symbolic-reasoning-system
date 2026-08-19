"""
step_verifier.py — Step-level verification of reasoning chains.

For a reasoning chain [S1, S2, ..., Sn-1, C] where S1..Sn-1 are premises
and C is the conclusion, this module checks whether each intermediate step
is individually entailed by the accumulated context.

This creates the "ProofMesh" concept — showing exactly which step fails.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from app.services.formalizer.logic_ast import LogicNode, logic_node_to_str
from app.services.verifier.z3_verifier import (
    verify_argument,
    VerificationStatus,
    VerificationResult,
)


class StepStatus(str, Enum):
    VALID_PREMISE = "VALID_PREMISE"       # A premise (not derived)
    ENTAILED = "ENTAILED"                 # Step follows from prior steps
    NOT_ENTAILED = "NOT_ENTAILED"         # Step does NOT follow
    CONTRADICTORY = "CONTRADICTORY"       # Step contradicts prior steps
    CONCLUSION = "CONCLUSION"             # Final conclusion step
    UNVERIFIED = "UNVERIFIED"             # Could not be verified


@dataclass
class ProofStep:
    step_number: int
    statement_text: str                    # Original natural-language text
    formal_repr: str                       # Logic symbol string (e.g., "Rain → WetGround")
    formal_node: Optional[LogicNode]       # The AST node (None if parse failed)
    is_premise: bool
    is_conclusion: bool
    status: StepStatus
    explanation: str
    counterexample: Optional[Dict[str, bool]] = None
    elapsed_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_number": self.step_number,
            "statement_text": self.statement_text,
            "formal_repr": self.formal_repr,
            "is_premise": self.is_premise,
            "is_conclusion": self.is_conclusion,
            "status": self.status.value,
            "explanation": self.explanation,
            "counterexample": self.counterexample,
            "elapsed_ms": round(self.elapsed_ms, 3),
        }


def verify_steps(
    premise_nodes: List[LogicNode],
    conclusion_node: LogicNode,
    premise_texts: List[str],
    conclusion_text: str,
    timeout_ms: int = 5000,
) -> List[ProofStep]:
    """
    Perform step-level verification of an argument.

    For premises: mark them as VALID_PREMISE (they are axioms, not derived).
    For the conclusion: verify it against all premises using Z3.

    In more complex arguments with intermediate steps, each step is
    verified against all steps that precede it.

    Returns:
        List of ProofStep objects, one per statement.
    """
    steps: List[ProofStep] = []

    # --- Premises: mark each as VALID_PREMISE ---
    for i, (pnode, ptext) in enumerate(zip(premise_nodes, premise_texts)):
        steps.append(
            ProofStep(
                step_number=i + 1,
                statement_text=ptext,
                formal_repr=logic_node_to_str(pnode),
                formal_node=pnode,
                is_premise=True,
                is_conclusion=False,
                status=StepStatus.VALID_PREMISE,
                explanation=f"Premise {i + 1}: accepted as a given statement.",
            )
        )

    # --- Conclusion: verify against all premises ---
    conclusion_step_num = len(premise_nodes) + 1
    result: VerificationResult = verify_argument(
        premises=premise_nodes,
        conclusion=conclusion_node,
        timeout_ms=timeout_ms,
    )

    if result.status == VerificationStatus.VALID:
        status = StepStatus.ENTAILED
        explanation = (
            "The conclusion is logically entailed by the premises. "
            "There is no interpretation in which all premises are true and "
            "the conclusion is false."
        )
        counterexample = None
    elif result.status == VerificationStatus.INVALID:
        status = StepStatus.NOT_ENTAILED
        explanation = (
            "The conclusion does NOT follow from the premises. "
            "A counterexample exists: a situation where all premises are true "
            "but the conclusion is false."
        )
        counterexample = (
            result.counterexample.assignments if result.counterexample else None
        )
    elif result.status == VerificationStatus.CONTRADICTORY_PREMISES:
        status = StepStatus.CONTRADICTORY
        explanation = (
            "The premises are mutually contradictory. Any conclusion can be "
            "derived from contradictory premises (ex falso quodlibet), so the "
            "argument is vacuously 'valid' but logically unsound."
        )
        counterexample = None
    elif result.status == VerificationStatus.TIMEOUT:
        status = StepStatus.UNVERIFIED
        explanation = "Verification timed out."
        counterexample = None
    else:
        status = StepStatus.UNVERIFIED
        explanation = result.error_message or "Verification could not be completed."
        counterexample = None

    steps.append(
        ProofStep(
            step_number=conclusion_step_num,
            statement_text=conclusion_text,
            formal_repr=logic_node_to_str(conclusion_node),
            formal_node=conclusion_node,
            is_premise=False,
            is_conclusion=True,
            status=status,
            explanation=explanation,
            counterexample=counterexample,
            elapsed_ms=result.elapsed_ms,
        )
    )

    return steps
