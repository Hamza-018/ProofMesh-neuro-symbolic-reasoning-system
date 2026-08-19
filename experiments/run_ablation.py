"""
experiments/run_ablation.py — Full research ablation runner (Conditions A, B, C, D + Ablations).

Conditions:
    A: LLM Only (Zero-shot Validity)
    B: LLM + Structured Reasoning (Natural Language Deduction)
    C: ProofMesh (LLM Formalize + Z3 SMT Solver)
    D: Enhanced ProofMesh (LLM Formalize + Z3 + Selective Counterexample-Guided Correction)
    D_NO_CANDIDATES: Condition D with single formalization candidate
    D_NO_CORRECTION: Condition D with correction disabled (= Condition C)

Outputs all CSV & JSON research artifacts to experiments/results/.
"""

from __future__ import annotations

import asyncio
import csv
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add backend and experiments root
root_path = Path(__file__).resolve().parent.parent
backend_path = root_path / "backend"
sys.path.insert(0, str(backend_path))
sys.path.insert(0, str(root_path))

from app.services.evaluator.baseline import BaselinePredictor, StructuredReasoningPredictor
from app.services.proof_pipeline import ProofPipeline
from app.services.evaluator.metrics import calculate_metrics, calculate_correction_metrics
from app.services.evaluator.error_analyzer import ErrorAnalyzer
from app.models.experiment import (
    AblationCondition,
    EvaluationMetrics,
    CorrectionMetrics,
    ExperimentExample,
    AblationResult,
    ExperimentSummary,
)
from experiments.statistics.bootstrap_ci import compute_bootstrap_ci
from experiments.statistics.mcnemar_test import run_mcnemar_test
from experiments.statistics.calibration import compute_ece, compute_brier_score

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger(__name__)

RESULTS_DIR = root_path / "experiments" / "results"
DATASET_PATH = root_path / "experiments" / "datasets" / "argument_dataset.json"


async def evaluate_condition(
    condition: AblationCondition,
    dataset: List[Dict[str, Any]],
    pipeline: ProofPipeline,
    baseline_a: BaselinePredictor,
    baseline_b: StructuredReasoningPredictor,
    max_examples: Optional[int] = None,
) -> AblationResult:
    """Evaluate a single experimental condition on the dataset."""
    items = dataset[:max_examples] if max_examples else dataset
    logger.info(f"Running condition {condition.value} on {len(items)} examples...")

    examples_out: List[ExperimentExample] = []
    ground_truth_list: List[str] = []
    predicted_list: List[str] = []
    formalization_list: List[bool] = []
    verification_list: List[bool] = []
    confidence_list: List[float] = []

    # Correction tracking
    initial_verdicts: List[str] = []
    final_verdicts: List[str] = []
    correction_triggered_list: List[bool] = []
    correction_rounds_list: List[int] = []
    formalization_errors_list: List[bool] = []

    for item in items:
        ex_id = item["id"]
        arg_text = item["argument"]
        gt = item["ground_truth"].strip().upper()
        pattern = item.get("logic_pattern", "unknown")
        diff = item.get("difficulty", "L1")

        start_t = time.perf_counter()

        pred = "UNKNOWN"
        form_success = True
        ver_status = "UNKNOWN"
        corr_status = "NOT_ATTEMPTED"
        confidence = 0.5
        trig = False
        rounds_count = 0
        err_tax = "NO_ERROR"

        try:
            if condition == AblationCondition.LLM_ONLY:
                res = await baseline_a.predict(arg_text)
                pred = res.get("verdict", "UNKNOWN")
                confidence = float(res.get("confidence", 0.5))
                ver_status = pred
                form_success = True
                err_tax = ErrorAnalyzer.classify(gt, pred, True, True, None, None, True)

            elif condition == AblationCondition.LLM_STRUCTURED:
                res = await baseline_b.predict(arg_text)
                pred = res.get("verdict", "UNKNOWN")
                confidence = float(res.get("confidence", 0.5))
                ver_status = pred
                form_success = True
                err_tax = ErrorAnalyzer.classify(gt, pred, True, True, None, None, True)

            elif condition == AblationCondition.LLM_Z3:
                # Standard ProofMesh (no correction)
                res = await pipeline.verify(arg_text, include_explanation=False, enable_correction=False, enable_candidates=False)
                ver_status = res.verification.status.value
                pred = "VALID" if res.verification.is_valid else "INVALID"
                form_success = res.formalization_success
                confidence = res.parse_confidence
                err_tax = ErrorAnalyzer.classify(gt, pred, form_success, True, ver_status, None, True)

            elif condition in (AblationCondition.ENHANCED_Z3_CORRECTION, AblationCondition.D_WITHOUT_CANDIDATES):
                # Condition D: Enhanced ProofMesh with selective correction
                enable_cands = (condition == AblationCondition.ENHANCED_Z3_CORRECTION)
                res = await pipeline.verify(arg_text, include_explanation=False, enable_correction=True, enable_candidates=enable_cands)
                ver_status = res.verification.status.value
                pred = "VALID" if res.verification.is_valid else "INVALID"
                form_success = res.formalization_success
                confidence = res.parse_confidence

                if res.correction_trace:
                    corr_status = res.correction_trace.status.value
                    trig = res.correction_trace.correction_triggered
                    rounds_count = res.correction_trace.total_rounds
                    init_v = "VALID" if res.correction_trace.initial_verdict == "VALID" else "INVALID"
                    initial_verdicts.append(init_v)
                else:
                    initial_verdicts.append(pred)

                final_verdicts.append(pred)
                correction_triggered_list.append(trig)
                correction_rounds_list.append(rounds_count)
                formalization_errors_list.append(corr_status in ("FORMALIZATION_CORRECTED", "FORMALIZATION_FAILED"))

                err_tax = ErrorAnalyzer.classify(gt, pred, form_success, True, ver_status, corr_status, True)

            elif condition == AblationCondition.D_WITHOUT_CORRECTION:
                # Ablation: D without correction (= C)
                res = await pipeline.verify(arg_text, include_explanation=False, enable_correction=False, enable_candidates=True)
                ver_status = res.verification.status.value
                pred = "VALID" if res.verification.is_valid else "INVALID"
                form_success = res.formalization_success
                confidence = res.parse_confidence
                err_tax = ErrorAnalyzer.classify(gt, pred, form_success, True, ver_status, None, True)

        except Exception as e:
            logger.error(f"Error evaluating {ex_id}: {e}")
            pred = "UNKNOWN"
            ver_status = "ERROR"
            form_success = False
            err_tax = "PARSING_ERROR"

        elapsed_ms = (time.perf_counter() - start_t) * 1000

        ground_truth_list.append(gt)
        predicted_list.append(pred)
        formalization_list.append(form_success)
        verification_list.append(ver_status not in ("UNKNOWN", "ERROR", "TIMEOUT"))
        confidence_list.append(confidence)

        examples_out.append(ExperimentExample(
            id=ex_id,
            argument=arg_text,
            ground_truth=gt,
            reasoning_pattern=pattern,
            difficulty=diff,
            predicted=pred,
            correct=(pred == gt),
            formalization_success=form_success,
            verification_status=ver_status,
            correction_status=corr_status if condition in (AblationCondition.ENHANCED_Z3_CORRECTION, AblationCondition.D_WITHOUT_CANDIDATES) else None,
            error_taxonomy=err_tax.value if hasattr(err_tax, "value") else str(err_tax),
            latency_ms=round(elapsed_ms, 2),
            error=None if pred != "UNKNOWN" else "Prediction error",
        ))

        # Respect API rate limits
        await asyncio.sleep(2.0)

    # Compute metrics
    metrics = calculate_metrics(ground_truth_list, predicted_list, formalization_list, verification_list)

    corr_metrics = None
    if condition in (AblationCondition.ENHANCED_Z3_CORRECTION, AblationCondition.D_WITHOUT_CANDIDATES) and initial_verdicts:
        corr_metrics = calculate_correction_metrics(
            ground_truth=ground_truth_list,
            initial_verdicts=initial_verdicts,
            final_verdicts=final_verdicts,
            correction_triggered=correction_triggered_list,
            correction_rounds_list=correction_rounds_list,
            formalization_errors=formalization_errors_list,
        )

    return AblationResult(
        condition=condition,
        metrics=metrics,
        correction_metrics=corr_metrics,
        examples=examples_out,
    )


def save_csv_results(condition_name: str, examples: List[ExperimentExample], output_path: Path):
    """Export detailed example-level CSV table."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id", "ground_truth", "predicted", "correct", "difficulty",
            "logic_pattern", "formalization_success", "verification_status",
            "correction_status", "error_taxonomy", "latency_ms", "argument"
        ])
        for ex in examples:
            writer.writerow([
                ex.id, ex.ground_truth, ex.predicted, ex.correct, ex.difficulty,
                ex.reasoning_pattern, ex.formalization_success, ex.verification_status,
                ex.correction_status or "N/A", ex.error_taxonomy or "NO_ERROR",
                ex.latency_ms, ex.argument
            ])


async def run_all_ablations(max_examples: Optional[int] = None) -> ExperimentSummary:
    """Run full ablation study across conditions and generate research artifacts."""
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATASET_PATH}. Run generate_dataset.py first.")

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    pipeline = ProofPipeline()
    baseline_a = BaselinePredictor()
    baseline_b = StructuredReasoningPredictor()

    conditions_to_run = [
        AblationCondition.LLM_ONLY,
        AblationCondition.LLM_STRUCTURED,
        AblationCondition.LLM_Z3,
        AblationCondition.ENHANCED_Z3_CORRECTION,
        AblationCondition.D_WITHOUT_CANDIDATES,
    ]

    all_results: Dict[str, AblationResult] = {}
    csv_map = {
        AblationCondition.LLM_ONLY: RESULTS_DIR / "llm_only_results.csv",
        AblationCondition.LLM_STRUCTURED: RESULTS_DIR / "structured_results.csv",
        AblationCondition.LLM_Z3: RESULTS_DIR / "proofmesh_results.csv",
        AblationCondition.ENHANCED_Z3_CORRECTION: RESULTS_DIR / "enhanced_proofmesh_results.csv",
        AblationCondition.D_WITHOUT_CANDIDATES: RESULTS_DIR / "ablation_no_candidates.csv",
    }

    for cond in conditions_to_run:
        res = await evaluate_condition(cond, dataset, pipeline, baseline_a, baseline_b, max_examples=max_examples)
        all_results[cond.value] = res
        save_csv_results(cond.value, res.examples, csv_map[cond])

    # 1. Combined Ablation Summary Table
    ablation_summary_file = RESULTS_DIR / "ablation_results.csv"
    with open(ablation_summary_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "condition", "accuracy", "precision", "recall", "f1",
            "false_positive_rate", "false_negative_rate", "formalization_rate",
            "total_examples", "correct", "ci_95_acc_lower", "ci_95_acc_upper"
        ])
        for cond_key, res in all_results.items():
            gt = [e.ground_truth for e in res.examples]
            pred = [e.predicted or "UNKNOWN" for e in res.examples]
            _, ci_l, ci_u = compute_bootstrap_ci(gt, pred, metric="accuracy")
            m = res.metrics
            writer.writerow([
                cond_key, m.accuracy, m.precision, m.recall, m.f1,
                m.false_positive_rate, m.false_negative_rate, m.formalization_success_rate,
                m.total_examples, m.correct, ci_l, ci_u
            ])

    # 2. Statistical Significance Tests (McNemar Tests)
    gt = [e.ground_truth for e in all_results[AblationCondition.LLM_ONLY.value].examples]
    p_a = [e.predicted or "UNKNOWN" for e in all_results[AblationCondition.LLM_ONLY.value].examples]
    p_b = [e.predicted or "UNKNOWN" for e in all_results[AblationCondition.LLM_STRUCTURED.value].examples]
    p_c = [e.predicted or "UNKNOWN" for e in all_results[AblationCondition.LLM_Z3.value].examples]
    p_d = [e.predicted or "UNKNOWN" for e in all_results[AblationCondition.ENHANCED_Z3_CORRECTION.value].examples]

    stat_tests = [
        run_mcnemar_test(gt, p_a, p_c, name1="A_LLM_ONLY", name2="C_PROOFMESH"),
        run_mcnemar_test(gt, p_c, p_d, name1="C_PROOFMESH", name2="D_ENHANCED_CORRECTION"),
        run_mcnemar_test(gt, p_a, p_d, name1="A_LLM_ONLY", name2="D_ENHANCED_CORRECTION"),
        run_mcnemar_test(gt, p_b, p_c, name1="B_STRUCTURED", name2="C_PROOFMESH"),
    ]

    with open(RESULTS_DIR / "statistical_results.json", "w", encoding="utf-8") as f:
        json.dump(stat_tests, f, indent=2)

    # 3. Error Taxonomy Breakdown for Condition D
    error_counts: Dict[str, int] = {}
    for ex in all_results[AblationCondition.ENHANCED_Z3_CORRECTION.value].examples:
        code = ex.error_taxonomy or "NO_ERROR"
        error_counts[code] = error_counts.get(code, 0) + 1

    with open(RESULTS_DIR / "error_analysis.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["error_taxonomy_code", "count", "percentage"])
        total_ex = len(all_results[AblationCondition.ENHANCED_Z3_CORRECTION.value].examples)
        for code, cnt in sorted(error_counts.items(), key=lambda x: -x[1]):
            writer.writerow([code, cnt, round(cnt / total_ex * 100, 2)])

    # 4. Master Summary JSON
    best_cond = max(all_results.items(), key=lambda x: x[1].metrics.accuracy)[0]
    c_acc = all_results[AblationCondition.LLM_Z3.value].metrics.accuracy
    a_acc = all_results[AblationCondition.LLM_ONLY.value].metrics.accuracy
    d_acc = all_results[AblationCondition.ENHANCED_Z3_CORRECTION.value].metrics.accuracy

    summary = ExperimentSummary(
        run_id=f"run_{int(time.time())}",
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
        dataset_size=len(dataset),
        ablation_comparison={k: v.metrics for k, v in all_results.items()},
        correction_metrics=all_results[AblationCondition.ENHANCED_Z3_CORRECTION.value].correction_metrics,
        statistical_tests=[],
        error_taxonomy_breakdown=error_counts,
        best_condition=best_cond,
        hypothesis_supported=(c_acc >= a_acc),
        notes=f"Empirical evaluation: A={a_acc}, C={c_acc}, D={d_acc}. Best condition={best_cond}.",
    )

    with open(RESULTS_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary.model_dump(), f, indent=2)

    logger.info(f"Ablation run complete. Artifacts written to {RESULTS_DIR}")
    return summary


if __name__ == "__main__":
    asyncio.run(run_all_ablations())
