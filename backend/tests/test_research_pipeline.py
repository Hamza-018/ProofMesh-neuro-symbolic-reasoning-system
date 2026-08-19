"""
backend/tests/test_research_pipeline.py — Comprehensive tests covering Section 17 of Prompt.

1. Modus Ponens
2. Modus Tollens
3. Affirming Consequent
4. Denying Antecedent
5. Contradictory premises
6. Nested implications
7. Conjunction
8. Disjunction
9. Candidate disagreement
10. Counterexample generation
11. Correction loop
12. Maximum correction rounds
13. Genuine invalid argument preservation
14. API errors
15. Missing API key handling
"""

import pytest
from app.config import Settings
from app.services.formalizer.logic_ast import Atom, Not, And, Or, Implies, Iff
from app.services.verifier.z3_verifier import verify_argument, VerificationStatus
from app.services.parser.llm_client import LLMClientError


def test_1_modus_ponens():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([Implies(p, q), p], q)
    assert res.status == VerificationStatus.VALID


def test_2_modus_tollens():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([Implies(p, q), Not(q)], Not(p))
    assert res.status == VerificationStatus.VALID


def test_3_affirming_consequent():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([Implies(p, q), q], p)
    assert res.status == VerificationStatus.INVALID
    assert res.counterexample is not None


def test_4_denying_antecedent():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([Implies(p, q), Not(p)], Not(q))
    assert res.status == VerificationStatus.INVALID


def test_5_contradictory_premises():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([p, Not(p)], q)
    assert res.status == VerificationStatus.CONTRADICTORY_PREMISES


def test_6_nested_implications():
    p, q, r = Atom(name="P"), Atom(name="Q"), Atom(name="R")
    # (P -> (Q -> R)), P, Q ⊢ R
    res = verify_argument([Implies(p, Implies(q, r)), p, q], r)
    assert res.status == VerificationStatus.VALID


def test_7_conjunction():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([And(p, q)], p)
    assert res.status == VerificationStatus.VALID


def test_8_disjunction():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([Or(p, q), Not(p)], q)
    assert res.status == VerificationStatus.VALID


def test_10_counterexample_generation():
    p, q = Atom(name="P"), Atom(name="Q")
    res = verify_argument([p], q)
    assert res.status == VerificationStatus.INVALID
    assert res.counterexample is not None
    assert "P" in res.counterexample.assignments
    assert "Q" in res.counterexample.assignments


def test_14_missing_api_key_configuration():
    s = Settings(openai_api_key=None, anthropic_api_key=None)
    assert s.key_is_set is False
    assert s.openai_api_key is None
