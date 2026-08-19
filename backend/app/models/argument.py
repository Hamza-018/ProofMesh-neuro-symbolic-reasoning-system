"""
models/argument.py — Pydantic models for API request/response and research schemas.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from enum import Enum


class VerificationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    CONTRADICTORY_PREMISES = "CONTRADICTORY_PREMISES"
    PARSING_ERROR = "PARSING_ERROR"
    UNSUPPORTED = "UNSUPPORTED"
    TIMEOUT = "TIMEOUT"
    UNKNOWN = "UNKNOWN"


class CorrectionStatus(str, Enum):
    NOT_ATTEMPTED = "NOT_ATTEMPTED"
    FORMALIZATION_ACCEPTED = "FORMALIZATION_ACCEPTED"
    FORMALIZATION_SUSPECTED = "FORMALIZATION_SUSPECTED"
    FORMALIZATION_CORRECTED = "FORMALIZATION_CORRECTED"
    GENUINE_INVALID = "GENUINE_INVALID"
    FORMALIZATION_FAILED = "FORMALIZATION_FAILED"
    MAX_ROUNDS_REACHED = "MAX_ROUNDS_REACHED"
    AMBIGUOUS = "AMBIGUOUS"


class CandidateAgreementStatus(str, Enum):
    AGREEMENT = "AGREEMENT"
    DISAGREEMENT = "DISAGREEMENT"
    AMBIGUOUS = "AMBIGUOUS"
    FORMALIZATION_FAILURE = "FORMALIZATION_FAILURE"


class TaxonomyErrorCode(str, Enum):
    NO_ERROR = "NO_ERROR"
    PARSING_ERROR = "PARSING_ERROR"
    FORMALIZATION_ERROR = "FORMALIZATION_ERROR"
    SOLVER_ERROR = "SOLVER_ERROR"
    CORRECTION_ERROR = "CORRECTION_ERROR"
    GENUINE_INVALID_ARGUMENT = "GENUINE_INVALID_ARGUMENT"
    AMBIGUOUS_LANGUAGE = "AMBIGUOUS_LANGUAGE"
    EXPLANATION_ERROR = "EXPLANATION_ERROR"


# --- Request Models ---

class VerifyRequest(BaseModel):
    argument: str = Field(..., min_length=10, max_length=5000,
                          description="The natural-language argument to verify.")
    include_explanation: bool = Field(True, description="Whether to generate human-readable explanation.")
    timeout_ms: int = Field(5000, ge=500, le=30000)
    enable_correction: bool = Field(False, description="Whether to enable selective counterexample-guided correction.")
    enable_candidates: bool = Field(False, description="Whether to generate multiple formalization candidates.")


class ParseRequest(BaseModel):
    argument: str = Field(..., min_length=10, max_length=5000)


class FormalizeRequest(BaseModel):
    premises: List[str] = Field(..., min_length=1)
    conclusion: str = Field(..., min_length=1)


# --- Response Sub-models ---

class PremiseResponse(BaseModel):
    text: str
    index: int
    formal_repr: Optional[str] = None
    atoms_used: List[str] = []
    confidence: float = 0.0
    parse_error: Optional[str] = None


class ConclusionResponse(BaseModel):
    text: str
    formal_repr: Optional[str] = None
    atoms_used: List[str] = []
    confidence: float = 0.0
    parse_error: Optional[str] = None


class ProofStepResponse(BaseModel):
    step_number: int
    statement_text: str
    formal_repr: str
    is_premise: bool
    is_conclusion: bool
    status: str
    explanation: str
    counterexample: Optional[Dict[str, bool]] = None
    elapsed_ms: float = 0.0


class FallacyResponse(BaseModel):
    fallacy_type: str
    confidence: str
    description: str
    evidence: str


class ExplanationResponse(BaseModel):
    explanation: str
    rule_applied: str
    key_insight: str
    confidence: float


class CounterExampleResponse(BaseModel):
    assignments: Dict[str, bool]
    readable: str


class VerificationDetailResponse(BaseModel):
    status: VerificationStatus
    is_valid: bool
    premises_satisfiable: bool
    counterexample: Optional[CounterExampleResponse] = None
    elapsed_ms: float
    z3_result_raw: Optional[str] = None
    error_message: Optional[str] = None


# --- Research Sub-models ---

class CorrectionRound(BaseModel):
    round_num: int
    counterexample: Optional[Dict[str, bool]] = None
    faithfulness_judgment: str
    critique: Optional[str] = None
    corrected_premises: List[str] = []
    corrected_conclusion: Optional[str] = None
    z3_status: str
    elapsed_ms: float = 0.0


class CorrectionTrace(BaseModel):
    correction_triggered: bool = False
    status: CorrectionStatus = CorrectionStatus.NOT_ATTEMPTED
    initial_verdict: str = "UNKNOWN"
    initial_counterexample: Optional[Dict[str, bool]] = None
    faithfulness: Optional[str] = None
    correction_reason: Optional[str] = None
    rounds: List[CorrectionRound] = []
    total_rounds: int = 0
    final_verdict: str = "UNKNOWN"
    final_counterexample: Optional[Dict[str, bool]] = None
    unnecessary_correction: bool = False


class CandidateResponse(BaseModel):
    candidate_id: int
    formal_premises: List[str]
    formal_conclusion: str
    syntax_valid: bool
    z3_result: str
    counterexample: Optional[Dict[str, bool]] = None
    structural_similarity: float = 1.0


# --- Main Response ---

class VerifyResponse(BaseModel):
    # Input
    argument: str

    # Parsing
    parse_confidence: float
    argument_type: str
    parse_notes: str = ""

    # Structure
    premises: List[PremiseResponse]
    conclusion: ConclusionResponse

    # Verification
    verification: VerificationDetailResponse

    # Proof steps
    proof_steps: List[ProofStepResponse]

    # Fallacies
    fallacies: List[FallacyResponse]

    # Explanation
    explanation: Optional[ExplanationResponse] = None

    # Meta
    formalization_success: bool
    formalization_failed_count: int
    all_atoms: List[str]

    # Graph data for frontend
    graph_nodes: List[Dict[str, Any]] = []
    graph_edges: List[Dict[str, Any]] = []

    # Research-grade fields
    correction_trace: Optional[CorrectionTrace] = None
    candidates: Optional[List[CandidateResponse]] = None
    candidate_agreement: Optional[CandidateAgreementStatus] = None


# --- Parse-only response ---

class ParseResponse(BaseModel):
    premises: List[PremiseResponse]
    conclusion: ConclusionResponse
    argument_type: str
    confidence: float
    notes: str = ""


# --- Formalize-only response ---

class FormalizeResponse(BaseModel):
    formalized_premises: List[PremiseResponse]
    formalized_conclusion: ConclusionResponse
    all_atoms: List[str]
    success: bool
    failed_count: int


# --- Health ---

class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    z3_available: bool
    llm_configured: bool
