"""
backend/tests/test_candidates.py — Unit tests for multi-candidate formalizer and agreement metrics.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.models.argument import CandidateAgreementStatus
from app.services.formalizer.candidate_formalizer import CandidateFormalizer
from app.services.formalizer.logic_ast import Atom, Implies


@pytest.mark.asyncio
async def test_candidate_formalizer_agreement():
    """Verify that identical candidates produce AGREEMENT status."""
    mock_formalizer = MagicMock()
    mock_formalizer._llm = MagicMock()
    mock_formalizer._llm.complete_json = AsyncMock(return_value={
        "premises": [{"natural_language": "If P then Q", "ast": {"type": "implies", "antecedent": {"type": "atom", "name": "P"}, "consequent": {"type": "atom", "name": "Q"}}}],
        "conclusion": {"natural_language": "Q", "ast": {"type": "atom", "name": "Q"}}
    })

    # Return valid FormalizationResult from _parse_response
    p = Atom(name="P")
    q = Atom(name="Q")
    mock_res = MagicMock()
    mock_res.get_premise_nodes.return_value = [Implies(p, q)]
    mock_res.get_conclusion_node.return_value = q
    mock_res.formalized_premises = [MagicMock(formal_str="P → Q", is_valid=lambda: True)]
    mock_res.formalized_conclusion = MagicMock(formal_str="Q", is_valid=lambda: True)
    mock_res.all_atoms = ["P", "Q"]
    mock_res.success = True
    mock_formalizer._parse_response.return_value = mock_res

    cf = CandidateFormalizer(formalizer=mock_formalizer, n_candidates=2)
    cands, agreement, form_result = await cf.generate_candidates(["If P then Q"], "Q")

    assert len(cands) == 2
    assert agreement == CandidateAgreementStatus.AGREEMENT
    assert cands[0].structural_similarity == 1.0
