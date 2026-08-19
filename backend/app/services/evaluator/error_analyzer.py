"""
services/evaluator/error_analyzer.py — Research-grade 8-class error taxonomy classification.

Categories:
    NO_ERROR
    PARSING_ERROR
    FORMALIZATION_ERROR
    SOLVER_ERROR
    CORRECTION_ERROR
    GENUINE_INVALID_ARGUMENT
    AMBIGUOUS_LANGUAGE
    EXPLANATION_ERROR
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from app.models.argument import TaxonomyErrorCode, VerificationStatus, CorrectionStatus


class ErrorAnalyzer:
    """Classifies verification and evaluation outcomes into the 8-class taxonomy."""

    @staticmethod
    def classify(
        gold_label: str,
        predicted_verdict: str,
        formalization_success: bool,
        parsing_success: bool = True,
        solver_status: Optional[str] = None,
        correction_status: Optional[str] = None,
        explanation_success: bool = True,
        is_ambiguous: bool = False,
    ) -> TaxonomyErrorCode:
        """
        Determine the precise taxonomy error code for an evaluation instance.
        """
        gold = gold_label.strip().upper()
        pred = predicted_verdict.strip().upper()

        if is_ambiguous:
            return TaxonomyErrorCode.AMBIGUOUS_LANGUAGE

        if not parsing_success:
            return TaxonomyErrorCode.PARSING_ERROR

        if not formalization_success:
            return TaxonomyErrorCode.FORMALIZATION_ERROR

        if solver_status in ("TIMEOUT", "UNSUPPORTED", "UNKNOWN"):
            return TaxonomyErrorCode.SOLVER_ERROR

        if correction_status in (CorrectionStatus.FORMALIZATION_FAILED.value, "CORRECTION_ERROR"):
            return TaxonomyErrorCode.CORRECTION_ERROR

        # If it was genuinely invalid and correctly identified as INVALID
        if gold == "INVALID" and pred == "INVALID":
            return TaxonomyErrorCode.GENUINE_INVALID_ARGUMENT

        # If predictions match
        if gold == pred:
            if not explanation_success:
                return TaxonomyErrorCode.EXPLANATION_ERROR
            return TaxonomyErrorCode.NO_ERROR

        # If prediction did not match gold
        # If solver verified an incorrect formalization
        if gold == "VALID" and pred == "INVALID":
            return TaxonomyErrorCode.FORMALIZATION_ERROR

        if gold == "INVALID" and pred == "VALID":
            return TaxonomyErrorCode.FORMALIZATION_ERROR

        return TaxonomyErrorCode.FORMALIZATION_ERROR
