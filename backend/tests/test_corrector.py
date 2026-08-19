"""
backend/tests/test_corrector.py — Unit tests for counterexample-guided correction and faithfulness.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.models.argument import CorrectionStatus
from app.services.formalizer.logic_ast import Atom, Implies, Not
from app.services.formalizer.logic_formalizer import FormalizationResult, FormalizedStatement
from app.services.verifier.z3_verifier import verify_argument, VerificationStatus
from app.services.correction.faithfulness_checker import FaithfulnessChecker, FaithfulnessResult
from app.services.correction.counterexample_guided_corrector import (
    CounterexampleGuidedCorrector,
    MAX_CORRECTION_ROUNDS,
)


@pytest.mark.asyncio
async def test_faithfulness_checker_faithful():
    """Verify that a faithful countermodel correctly returns FAITHFUL."""
    mock_llm = MagicMock()
    mock_llm.complete_json = AsyncMock(return_value={
        "faithfulness": "FAITHFUL",
        "reasoning": "The counterexample reflects the genuine invalidity of affirming the consequent.",
        "suspected_formalization_error": None,
    })

    checker = FaithfulnessChecker(llm_client=mock_llm)
    res = await checker.check_faithfulness(
        premises=["If it rains, the grass is wet.", "The grass is wet."],
        conclusion="It rains.",
        formal_premises=["Rain → WetGrass", "WetGrass"],
        formal_conclusion="Rain",
        countermodel={"Rain": False, "WetGrass": True},
    )

    assert res.is_faithful is True
    assert res.faithfulness == "FAITHFUL"


@pytest.mark.asyncio
async def test_corrector_genuine_invalid_preserved():
    """Verify that a genuine invalid argument is NOT converted to VALID."""
    p = Atom(name="Rain")
    q = Atom(name="Wet")
    prem1 = FormalizedStatement(natural_language="If it rains, wet", formal_node=Implies(p, q), formal_str="Rain → Wet", atoms_used=["Rain", "Wet"], confidence=0.9)
    prem2 = FormalizedStatement(natural_language="Wet", formal_node=q, formal_str="Wet", atoms_used=["Wet"], confidence=0.9)
    conc = FormalizedStatement(natural_language="Rain", formal_node=p, formal_str="Rain", atoms_used=["Rain"], confidence=0.9)

    form_res = FormalizationResult(
        formalized_premises=[prem1, prem2],
        formalized_conclusion=conc,
        all_atoms=["Rain", "Wet"],
        success=True,
        failed_count=0,
    )

    initial_ver = verify_argument([Implies(p, q), q], p)
    assert initial_ver.status == VerificationStatus.INVALID

    mock_checker = MagicMock()
    mock_checker.check_faithfulness = AsyncMock(return_value=FaithfulnessResult(
        faithfulness="FAITHFUL",
        reasoning="Genuine fallacy.",
        suspected_formalization_error=None,
    ))

    corrector = CounterexampleGuidedCorrector(faithfulness_checker=mock_checker)
    final_form, final_ver, trace = await corrector.correct(
        premise_texts=["If it rains, wet", "Wet"],
        conclusion_text="Rain",
        initial_formalization=form_res,
        initial_verification=initial_ver,
    )

    assert trace.status == CorrectionStatus.GENUINE_INVALID
    assert trace.correction_triggered is False
    assert final_ver.status == VerificationStatus.INVALID


@pytest.mark.asyncio
async def test_corrector_max_rounds_respected():
    """Verify that correction strictly terminates at MAX_CORRECTION_ROUNDS = 2."""
    p = Atom(name="P")
    q = Atom(name="Q")
    prem1 = FormalizedStatement(natural_language="P", formal_node=p, formal_str="P", atoms_used=["P"], confidence=0.9)
    conc = FormalizedStatement(natural_language="Q", formal_node=q, formal_str="Q", atoms_used=["Q"], confidence=0.9)

    form_res = FormalizationResult(
        formalized_premises=[prem1],
        formalized_conclusion=conc,
        all_atoms=["P", "Q"],
        success=True,
        failed_count=0,
    )

    initial_ver = verify_argument([p], q)

    mock_checker = MagicMock()
    mock_checker.check_faithfulness = AsyncMock(return_value=FaithfulnessResult(
        faithfulness="NOT_FAITHFUL",
        reasoning="Formalization missed implication premise.",
        suspected_formalization_error="Should be P -> Q",
    ))

    mock_llm = MagicMock()
    # Mock LLM returning still-invalid formalization in all rounds
    mock_llm.complete_json = AsyncMock(return_value={
        "premises": [{"natural_language": "P", "ast": {"type": "atom", "name": "P"}}],
        "conclusion": {"natural_language": "Q", "ast": {"type": "atom", "name": "Q"}},
        "correction_explanation": "Attempted fix",
    })

    corrector = CounterexampleGuidedCorrector(llm_client=mock_llm, faithfulness_checker=mock_checker)
    final_form, final_ver, trace = await corrector.correct(
        premise_texts=["P"],
        conclusion_text="Q",
        initial_formalization=form_res,
        initial_verification=initial_ver,
    )

    assert trace.total_rounds <= MAX_CORRECTION_ROUNDS
    assert trace.status == CorrectionStatus.MAX_ROUNDS_REACHED
