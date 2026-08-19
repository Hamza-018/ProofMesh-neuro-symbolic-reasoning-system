"""
fallacy_detector.py — Deterministic rule-based fallacy detection.

This module implements pattern-matching rules against the formal AST.
It does NOT use an LLM or Z3 for fallacy detection — only structural
pattern matching on the logic tree.

IMPORTANT: Only reports a fallacy when the rule definitively matches.
Does not attempt to detect every possible fallacy.

Supported patterns:
    - Affirming the consequent:  P→Q, Q  ∴ P
    - Denying the antecedent:    P→Q, ¬P ∴ ¬Q
    - Circular reasoning:        Conclusion appears in premises (syntactic)
    - Contradictory premises:    Detected via Z3 (premises UNSAT) — imported from verifier
    - Non sequitur:              Conclusion shares no atoms with any premise
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.services.formalizer.logic_ast import (
    Atom, Not, And, Or, Implies, Iff, LogicNode,
    collect_atoms, logic_node_to_str,
)


class FallacyType(str):
    AFFIRMING_CONSEQUENT = "AFFIRMING_THE_CONSEQUENT"
    DENYING_ANTECEDENT = "DENYING_THE_ANTECEDENT"
    CIRCULAR_REASONING = "CIRCULAR_REASONING"
    CONTRADICTORY_PREMISES = "CONTRADICTORY_PREMISES"
    NON_SEQUITUR = "NON_SEQUITUR"


@dataclass
class FallacyReport:
    fallacy_type: str
    confidence: str    # "HIGH" | "MEDIUM"
    description: str
    evidence: str      # Human-readable explanation of what was matched

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fallacy_type": self.fallacy_type,
            "confidence": self.confidence,
            "description": self.description,
            "evidence": self.evidence,
        }


# --- Helper functions ---

def _atoms_match(a: LogicNode, b: LogicNode) -> bool:
    """Return True if both nodes are the same Atom."""
    return isinstance(a, Atom) and isinstance(b, Atom) and a.name == b.name


def _is_negation_of(node: LogicNode, target: LogicNode) -> bool:
    """Return True if node is ¬target."""
    return isinstance(node, Not) and _structurally_equal(node.operand, target)


def _structurally_equal(a: LogicNode, b: LogicNode) -> bool:
    """Shallow structural equality check."""
    if type(a) != type(b):
        return False
    if isinstance(a, Atom):
        return a.name == b.name
    elif isinstance(a, Not):
        return _structurally_equal(a.operand, b.operand)
    elif isinstance(a, (And, Or, Iff)):
        return (
            _structurally_equal(a.left, b.left)
            and _structurally_equal(a.right, b.right)
        )
    elif isinstance(a, Implies):
        return (
            _structurally_equal(a.antecedent, b.antecedent)
            and _structurally_equal(a.consequent, b.consequent)
        )
    else:
        return True  # Contradiction / Tautology — same type means equal


def _get_implications(premises: List[LogicNode]) -> List[Implies]:
    """Return all Implies nodes from the premise list."""
    return [p for p in premises if isinstance(p, Implies)]


# --- Fallacy detection functions ---

def _check_affirming_consequent(
    premises: List[LogicNode],
    conclusion: LogicNode,
) -> Optional[FallacyReport]:
    """
    Affirming the consequent:
        P → Q, Q  ∴ P

    Pattern: there exists P→Q in premises, Q in premises, conclusion is P.
    """
    implications = _get_implications(premises)

    for impl in implications:
        P = impl.antecedent
        Q = impl.consequent

        # Check if Q appears as a premise
        q_is_premise = any(_structurally_equal(p, Q) for p in premises if p is not impl)

        # Check if conclusion is P
        conclusion_is_P = _structurally_equal(conclusion, P)

        if q_is_premise and conclusion_is_P:
            return FallacyReport(
                fallacy_type=FallacyType.AFFIRMING_CONSEQUENT,
                confidence="HIGH",
                description=(
                    "Affirming the consequent: concluding the cause from the effect. "
                    "Just because Q is true and P→Q, does not mean P must be true."
                ),
                evidence=(
                    f"Found: ({logic_node_to_str(P)} → {logic_node_to_str(Q)}) "
                    f"and premise ({logic_node_to_str(Q)}), "
                    f"concluding ({logic_node_to_str(conclusion)}). "
                    f"This is formally: P→Q, Q ∴ P — invalid."
                ),
            )
    return None


def _check_denying_antecedent(
    premises: List[LogicNode],
    conclusion: LogicNode,
) -> Optional[FallacyReport]:
    """
    Denying the antecedent:
        P → Q, ¬P  ∴ ¬Q

    Pattern: there exists P→Q in premises, ¬P in premises, conclusion is ¬Q.
    """
    implications = _get_implications(premises)

    for impl in implications:
        P = impl.antecedent
        Q = impl.consequent

        # Check if ¬P appears as a premise
        not_p_is_premise = any(
            _is_negation_of(p, P) for p in premises if p is not impl
        )

        # Check if conclusion is ¬Q
        conclusion_is_not_Q = _is_negation_of(conclusion, Q)

        if not_p_is_premise and conclusion_is_not_Q:
            return FallacyReport(
                fallacy_type=FallacyType.DENYING_ANTECEDENT,
                confidence="HIGH",
                description=(
                    "Denying the antecedent: concluding the negation of the effect "
                    "from the negation of the cause. "
                    "¬P does not entail ¬Q when only P→Q is known."
                ),
                evidence=(
                    f"Found: ({logic_node_to_str(P)} → {logic_node_to_str(Q)}) "
                    f"and premise ¬{logic_node_to_str(P)}, "
                    f"concluding ¬{logic_node_to_str(Q)}. "
                    f"This is formally: P→Q, ¬P ∴ ¬Q — invalid."
                ),
            )
    return None


def _check_circular_reasoning(
    premises: List[LogicNode],
    conclusion: LogicNode,
) -> Optional[FallacyReport]:
    """
    Circular reasoning (begging the question):
    The conclusion appears syntactically identical to a premise.
    """
    for p in premises:
        if _structurally_equal(p, conclusion):
            return FallacyReport(
                fallacy_type=FallacyType.CIRCULAR_REASONING,
                confidence="HIGH",
                description=(
                    "Circular reasoning (begging the question): "
                    "the conclusion is identical to one of the premises, "
                    "making the argument trivially self-supporting."
                ),
                evidence=(
                    f"Conclusion ({logic_node_to_str(conclusion)}) "
                    f"is structurally identical to premise ({logic_node_to_str(p)})."
                ),
            )
    return None


def _check_non_sequitur(
    premises: List[LogicNode],
    conclusion: LogicNode,
) -> Optional[FallacyReport]:
    """
    Non sequitur: conclusion shares no propositional atoms with any premise.
    This is a strong structural indicator of irrelevance.
    """
    premise_atoms: set[str] = set()
    for p in premises:
        premise_atoms |= collect_atoms(p)

    conclusion_atoms = collect_atoms(conclusion)

    if not conclusion_atoms & premise_atoms:
        return FallacyReport(
            fallacy_type=FallacyType.NON_SEQUITUR,
            confidence="MEDIUM",
            description=(
                "Non sequitur: the conclusion shares no propositional variables "
                "with the premises. The argument appears to be logically disconnected."
            ),
            evidence=(
                f"Premise atoms: {{{', '.join(sorted(premise_atoms))}}}. "
                f"Conclusion atoms: {{{', '.join(sorted(conclusion_atoms))}}}. "
                f"No overlap detected."
            ),
        )
    return None


# --- Main entry point ---

def detect_fallacies(
    premises: List[LogicNode],
    conclusion: LogicNode,
    premises_contradictory: bool = False,
) -> List[FallacyReport]:
    """
    Run all deterministic fallacy detection rules.

    Args:
        premises: List of LogicNode premises.
        conclusion: The LogicNode conclusion.
        premises_contradictory: Whether Z3 already detected contradictory premises.

    Returns:
        List of FallacyReport objects (may be empty).
    """
    reports: List[FallacyReport] = []

    if not premises:
        return reports

    # Contradictory premises (already detected by Z3 verifier)
    if premises_contradictory:
        reports.append(
            FallacyReport(
                fallacy_type=FallacyType.CONTRADICTORY_PREMISES,
                confidence="HIGH",
                description=(
                    "Contradictory premises: the set of premises is logically inconsistent. "
                    "Any conclusion follows from contradictory premises "
                    "(ex falso quodlibet), making the argument trivially 'valid' but unsound."
                ),
                evidence="Z3 determined that the premises are jointly unsatisfiable.",
            )
        )

    # Rule-based checks
    for check_fn in [
        _check_circular_reasoning,
        _check_affirming_consequent,
        _check_denying_antecedent,
        _check_non_sequitur,
    ]:
        result = check_fn(premises, conclusion)
        if result is not None:
            reports.append(result)

    return reports
