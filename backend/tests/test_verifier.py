"""
tests/test_verifier.py — Unit tests for the Z3 verification engine.

These tests operate entirely on the Logic AST + Z3 layer.
No LLM calls. No network. Pure symbolic reasoning.

Covers:
    Valid:   Modus ponens, modus tollens, hypothetical syllogism, disjunctive syllogism
    Invalid: Affirming consequent, denying antecedent, non sequitur, unrelated conclusion
    Special: Contradictory premises, tautology conclusion, circular reasoning detection
"""

import sys
import os

# Allow running from backend/ directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from app.services.formalizer.logic_ast import (
    Atom, Not, And, Or, Implies, Iff, Contradiction, Tautology,
    node_from_dict, collect_atoms, logic_node_to_str,
)
from app.services.verifier.z3_verifier import (
    verify_argument, VerificationStatus, check_tautology, check_satisfiable,
)
from app.services.verifier.step_verifier import verify_steps, StepStatus
from app.services.fallacy.fallacy_detector import detect_fallacies, FallacyType


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def atom(name: str) -> Atom:
    return Atom(name=name)

def implies(a, b) -> Implies:
    return Implies(antecedent=a, consequent=b)

def not_(a) -> Not:
    return Not(operand=a)

def and_(a, b) -> And:
    return And(left=a, right=b)

def or_(a, b) -> Or:
    return Or(left=a, right=b)


# ─────────────────────────────────────────────────────────────────────────────
# VALID ARGUMENT TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestValidArguments:

    def test_modus_ponens(self):
        """
        Rain → WetGround
        Rain
        ∴ WetGround
        """
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), Rain]
        conclusion = WetGround

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True
        assert result.counterexample is None

    def test_modus_tollens(self):
        """
        Rain → WetGround
        ¬WetGround
        ∴ ¬Rain
        """
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), not_(WetGround)]
        conclusion = not_(Rain)

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_hypothetical_syllogism(self):
        """
        P → Q
        Q → R
        ∴ P → R
        """
        P = atom("P")
        Q = atom("Q")
        R = atom("R")
        premises = [implies(P, Q), implies(Q, R)]
        conclusion = implies(P, R)

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_disjunctive_syllogism(self):
        """
        P ∨ Q
        ¬P
        ∴ Q
        """
        P = atom("P")
        Q = atom("Q")
        premises = [or_(P, Q), not_(P)]
        conclusion = Q

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_conjunction_elimination(self):
        """
        P ∧ Q
        ∴ P
        """
        P = atom("P")
        Q = atom("Q")
        premises = [and_(P, Q)]
        conclusion = P

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_chain_three_premises(self):
        """
        Mortal → Dies
        Human → Mortal
        Socrates is Human
        ∴ Socrates Dies   (encoded as: Dies, since we collapse Socrates into atoms)

        Simplified: Human, Human → Mortal, Mortal → Dies ∴ Dies
        """
        Human = atom("Human")
        Mortal = atom("Mortal")
        Dies = atom("Dies")
        premises = [Human, implies(Human, Mortal), implies(Mortal, Dies)]
        conclusion = Dies

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_double_negation(self):
        """
        ¬¬P ∴ P  (double negation elimination)
        """
        P = atom("P")
        premises = [not_(not_(P))]
        conclusion = P

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True


# ─────────────────────────────────────────────────────────────────────────────
# INVALID ARGUMENT TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestInvalidArguments:

    def test_affirming_the_consequent(self):
        """
        Rain → WetGround
        WetGround
        ∴ Rain              ← INVALID
        """
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), WetGround]
        conclusion = Rain

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.INVALID
        assert result.is_valid is False
        assert result.counterexample is not None   # should expose a model

    def test_denying_the_antecedent(self):
        """
        Rain → WetGround
        ¬Rain
        ∴ ¬WetGround        ← INVALID
        """
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), not_(Rain)]
        conclusion = not_(WetGround)

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.INVALID
        assert result.is_valid is False
        assert result.counterexample is not None

    def test_non_sequitur(self):
        """
        Sky is Blue
        ∴ Cats can fly       ← INVALID (no logical connection)
        """
        SkyBlue = atom("SkyBlue")
        CatsFly = atom("CatsFly")
        premises = [SkyBlue]
        conclusion = CatsFly

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.INVALID
        assert result.is_valid is False

    def test_wrong_disjunction(self):
        """
        P ∨ Q
        P
        ∴ ¬Q                ← INVALID (P and Q could both be true)
        """
        P = atom("P")
        Q = atom("Q")
        premises = [or_(P, Q), P]
        conclusion = not_(Q)

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.INVALID
        assert result.is_valid is False

    def test_reversed_implication(self):
        """
        A → B
        ∴ B → A             ← INVALID
        """
        A = atom("A")
        B = atom("B")
        premises = [implies(A, B)]
        conclusion = implies(B, A)

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.INVALID
        assert result.is_valid is False


# ─────────────────────────────────────────────────────────────────────────────
# SPECIAL CASES
# ─────────────────────────────────────────────────────────────────────────────

class TestSpecialCases:

    def test_contradictory_premises(self):
        """
        P
        ¬P
        ∴ Q              ← CONTRADICTORY_PREMISES (not just invalid)
        """
        P = atom("P")
        Q = atom("Q")
        premises = [P, not_(P)]
        conclusion = Q

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.CONTRADICTORY_PREMISES
        assert result.premises_satisfiable is False

    def test_tautology_conclusion_always_valid(self):
        """
        P → Q
        ∴ P ∨ ¬P           ← Always VALID (tautology conclusion)
        """
        P = atom("P")
        Q = atom("Q")
        premises = [implies(P, Q)]
        conclusion = or_(P, not_(P))

        result = verify_argument(premises, conclusion)
        assert result.status == VerificationStatus.VALID
        assert result.is_valid is True

    def test_no_premises_fails(self):
        """Empty premise list should return PARSING_ERROR."""
        conclusion = atom("P")
        result = verify_argument([], conclusion)
        assert result.status == VerificationStatus.PARSING_ERROR

    def test_counterexample_structure(self):
        """Counterexample for affirming consequent should expose Rain and WetGround."""
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), WetGround]
        conclusion = Rain

        result = verify_argument(premises, conclusion)
        assert result.counterexample is not None
        assert "Rain" in result.counterexample.assignments
        assert "WetGround" in result.counterexample.assignments
        # In the counterexample: WetGround=True, Rain=False
        assert result.counterexample.assignments["WetGround"] is True
        assert result.counterexample.assignments["Rain"] is False


# ─────────────────────────────────────────────────────────────────────────────
# LOGIC AST TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestLogicAST:

    def test_atom_str(self):
        a = Atom("Rain")
        assert str(a) == "Rain"

    def test_implies_str(self):
        Rain = Atom("Rain")
        WetGround = Atom("WetGround")
        i = Implies(antecedent=Rain, consequent=WetGround)
        assert "Rain" in str(i)
        assert "WetGround" in str(i)
        assert "→" in str(i)

    def test_not_str(self):
        P = Atom("P")
        n = Not(operand=P)
        assert "¬" in str(n)

    def test_collect_atoms(self):
        P = Atom("P")
        Q = Atom("Q")
        R = Atom("R")
        tree = And(left=Implies(antecedent=P, consequent=Q), right=Not(operand=R))
        atoms = collect_atoms(tree)
        assert atoms == {"P", "Q", "R"}

    def test_node_from_dict_atom(self):
        d = {"type": "atom", "name": "Rain"}
        node = node_from_dict(d)
        assert isinstance(node, Atom)
        assert node.name == "Rain"

    def test_node_from_dict_implies(self):
        d = {
            "type": "implies",
            "antecedent": {"type": "atom", "name": "Rain"},
            "consequent": {"type": "atom", "name": "WetGround"},
        }
        node = node_from_dict(d)
        assert isinstance(node, Implies)
        assert isinstance(node.antecedent, Atom)
        assert node.antecedent.name == "Rain"

    def test_node_from_dict_nested(self):
        d = {
            "type": "not",
            "operand": {
                "type": "and",
                "left": {"type": "atom", "name": "A"},
                "right": {"type": "atom", "name": "B"},
            },
        }
        node = node_from_dict(d)
        assert isinstance(node, Not)
        assert isinstance(node.operand, And)

    def test_node_from_dict_invalid_type(self):
        with pytest.raises(ValueError):
            node_from_dict({"type": "unknown_type"})

    def test_node_from_dict_missing_name(self):
        with pytest.raises(ValueError):
            node_from_dict({"type": "atom"})

    def test_atom_name_sanitization(self):
        """Atom names with spaces should be sanitized to underscores."""
        d = {"type": "atom", "name": "wet ground"}
        node = node_from_dict(d)
        assert isinstance(node, Atom)
        assert " " not in node.name

    def test_to_dict_roundtrip(self):
        """LogicNode → dict → LogicNode should produce equivalent structure."""
        original = Implies(
            antecedent=Atom("P"),
            consequent=And(left=Atom("Q"), right=Not(operand=Atom("R"))),
        )
        d = original.to_dict()
        reconstructed = node_from_dict(d)
        assert isinstance(reconstructed, Implies)
        assert isinstance(reconstructed.consequent, And)


# ─────────────────────────────────────────────────────────────────────────────
# FALLACY DETECTION TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestFallacyDetection:

    def test_affirming_consequent_detected(self):
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), WetGround]
        conclusion = Rain
        fallacies = detect_fallacies(premises, conclusion)
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.AFFIRMING_CONSEQUENT in types

    def test_denying_antecedent_detected(self):
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), not_(Rain)]
        conclusion = not_(WetGround)
        fallacies = detect_fallacies(premises, conclusion)
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.DENYING_ANTECEDENT in types

    def test_circular_reasoning_detected(self):
        P = atom("P")
        Q = atom("Q")
        # Conclusion is the same as premise
        premises = [P, Q]
        conclusion = P
        fallacies = detect_fallacies(premises, conclusion)
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.CIRCULAR_REASONING in types

    def test_non_sequitur_detected(self):
        SkyBlue = atom("SkyBlue")
        CatsFly = atom("CatsFly")
        premises = [SkyBlue]
        conclusion = CatsFly
        fallacies = detect_fallacies(premises, conclusion)
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.NON_SEQUITUR in types

    def test_contradictory_premises_reported(self):
        P = atom("P")
        Q = atom("Q")
        premises = [P, not_(P)]
        conclusion = Q
        fallacies = detect_fallacies(premises, conclusion, premises_contradictory=True)
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.CONTRADICTORY_PREMISES in types

    def test_valid_modus_ponens_no_fallacy(self):
        """Modus ponens should NOT trigger any fallacy."""
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premises = [implies(Rain, WetGround), Rain]
        conclusion = WetGround
        fallacies = detect_fallacies(premises, conclusion)
        # May or may not have circular (it doesn't here), but must not have
        # affirming consequent or denying antecedent
        types = [f.fallacy_type for f in fallacies]
        assert FallacyType.AFFIRMING_CONSEQUENT not in types
        assert FallacyType.DENYING_ANTECEDENT not in types


# ─────────────────────────────────────────────────────────────────────────────
# STEP VERIFIER TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestStepVerifier:

    def test_modus_ponens_steps(self):
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premise_nodes = [implies(Rain, WetGround), Rain]
        conclusion_node = WetGround
        premise_texts = ["If it rains, the ground is wet.", "It is raining."]
        conclusion_text = "Therefore, the ground is wet."

        steps = verify_steps(premise_nodes, conclusion_node, premise_texts, conclusion_text)
        assert len(steps) == 3

        # Premises are VALID_PREMISE
        assert steps[0].status == StepStatus.VALID_PREMISE
        assert steps[1].status == StepStatus.VALID_PREMISE

        # Conclusion is ENTAILED
        assert steps[2].status == StepStatus.ENTAILED
        assert steps[2].is_conclusion is True

    def test_affirming_consequent_steps(self):
        Rain = atom("Rain")
        WetGround = atom("WetGround")
        premise_nodes = [implies(Rain, WetGround), WetGround]
        conclusion_node = Rain
        premise_texts = ["If it rains, the ground is wet.", "The ground is wet."]
        conclusion_text = "Therefore, it is raining."

        steps = verify_steps(premise_nodes, conclusion_node, premise_texts, conclusion_text)
        # Conclusion should be NOT_ENTAILED
        assert steps[-1].status == StepStatus.NOT_ENTAILED
        assert steps[-1].counterexample is not None


# ─────────────────────────────────────────────────────────────────────────────
# TAUTOLOGY AND SAT CHECKS
# ─────────────────────────────────────────────────────────────────────────────

class TestTautologyAndSat:

    def test_pnot_p_is_tautology(self):
        P = atom("P")
        taut = or_(P, not_(P))
        assert check_tautology(taut) is True

    def test_p_and_not_p_not_satisfiable(self):
        P = atom("P")
        contradiction = and_(P, not_(P))
        assert check_satisfiable(contradiction) is False

    def test_implication_satisfiable(self):
        P = atom("P")
        Q = atom("Q")
        impl = implies(P, Q)
        assert check_satisfiable(impl) is True
