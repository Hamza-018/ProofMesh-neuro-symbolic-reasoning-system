"""
models/experiment.py — Pydantic models for evaluation, ablation, correction, and statistical experiments.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from enum import Enum


class AblationCondition(str, Enum):
    LLM_ONLY = "A_LLM_ONLY"
    LLM_STRUCTURED = "B_LLM_STRUCTURED"
    LLM_Z3 = "C_LLM_Z3"
    ENHANCED_Z3_CORRECTION = "D_ENHANCED_Z3_CORRECTION"
    D_WITHOUT_CANDIDATES = "D_WITHOUT_CANDIDATES"
    D_WITHOUT_CORRECTION = "D_WITHOUT_CORRECTION"


class EvaluationMetrics(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1: float
    false_positive_rate: float
    false_negative_rate: float
    formalization_success_rate: float
    verification_success_rate: float
    total_examples: int
    correct: int
    true_positives: int
    true_negatives: int
    false_positives: int
    false_negatives: int
    formalization_failures: int
    errors: int


class CorrectionMetrics(BaseModel):
    correction_success_rate: float = 0.0
    correction_precision: float = 0.0
    correction_recall: float = 0.0
    unnecessary_correction_rate: float = 0.0
    avg_correction_rounds: float = 0.0
    accuracy_before_correction: float = 0.0
    accuracy_after_correction: float = 0.0
    total_corrected_attempts: int = 0
    total_warranted_corrections: int = 0
    total_unnecessary_corrections: int = 0


class RobustnessMetrics(BaseModel):
    paraphrase_consistency: float = 0.0
    premise_reorder_consistency: float = 0.0
    atom_rename_consistency: float = 0.0
    distractor_consistency: float = 0.0
    sentence_restructure_consistency: float = 0.0
    equivalent_wording_consistency: float = 0.0
    overall_robustness_score: float = 0.0
    total_transformations: int = 0


class StatisticalTestResult(BaseModel):
    comparison_name: str
    condition_1: str
    condition_2: str
    sample_size: int
    test_type: str  # "mcnemar" | "bootstrap_ci"
    statistic: float
    p_value: Optional[float] = None
    significant_at_05: bool = False
    ci_95_lower: Optional[float] = None
    ci_95_upper: Optional[float] = None
    effect_direction: str = "TIE"


class ExperimentExample(BaseModel):
    id: str
    argument: str
    ground_truth: str           # "VALID" | "INVALID"
    reasoning_pattern: str
    difficulty: str             # "simple" | "intermediate" | "complex" | "L1" | "L2" | "L3" | "L4"
    predicted: Optional[str] = None
    correct: Optional[bool] = None
    formalization_success: Optional[bool] = None
    verification_status: Optional[str] = None
    correction_status: Optional[str] = None
    error_taxonomy: Optional[str] = None
    latency_ms: float = 0.0
    error: Optional[str] = None


class AblationResult(BaseModel):
    condition: AblationCondition
    metrics: EvaluationMetrics
    correction_metrics: Optional[CorrectionMetrics] = None
    examples: List[ExperimentExample]


class ExperimentRun(BaseModel):
    run_id: str
    timestamp: str
    dataset_size: int
    conditions: List[AblationCondition]
    results: Dict[str, Any]


class ExperimentSummary(BaseModel):
    run_id: str
    timestamp: str
    dataset_size: int
    ablation_comparison: Dict[str, EvaluationMetrics]
    correction_metrics: Optional[CorrectionMetrics] = None
    robustness_metrics: Optional[RobustnessMetrics] = None
    statistical_tests: List[StatisticalTestResult] = []
    error_taxonomy_breakdown: Dict[str, int] = {}
    best_condition: str = ""
    hypothesis_supported: bool = False
    notes: str = ""
