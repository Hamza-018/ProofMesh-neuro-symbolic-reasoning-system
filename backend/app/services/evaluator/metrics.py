"""
evaluator/metrics.py — Evaluation, correction, and robustness metric calculations.

All metrics are computed mathematically from empirical experimental data arrays.
No fabrication. No hardcoding.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from app.models.experiment import (
    EvaluationMetrics,
    CorrectionMetrics,
    RobustnessMetrics,
)


def calculate_metrics(
    ground_truth: List[str],    # "VALID" or "INVALID"
    predicted: List[str],       # "VALID", "INVALID", or "UNKNOWN"
    formalization_results: List[bool],   # True if formalization succeeded
    verification_results: List[bool],    # True if Z3 verification ran
) -> EvaluationMetrics:
    """
    Calculate classification and formalization metrics.

    VALID = positive class (is_valid = True)
    INVALID = negative class (is_valid = False)
    """
    assert len(ground_truth) == len(predicted), "Length mismatch"
    n = len(ground_truth)

    tp = tn = fp = fn = 0
    correct = 0
    errors = 0

    for gt, pred in zip(ground_truth, predicted):
        gt_valid = (gt == "VALID")
        pred_valid = (pred == "VALID")
        pred_unknown = (pred == "UNKNOWN")

        if pred_unknown:
            errors += 1
            if gt_valid:
                fn += 1
            else:
                fp += 1
        else:
            if gt_valid and pred_valid:
                tp += 1
                correct += 1
            elif not gt_valid and not pred_valid:
                tn += 1
                correct += 1
            elif not gt_valid and pred_valid:
                fp += 1
            else:
                fn += 1

    accuracy = correct / n if n > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0 else 0.0
    )
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    form_success = sum(formalization_results)
    form_total = len(formalization_results)
    form_rate = form_success / form_total if form_total > 0 else 0.0

    ver_success = sum(verification_results)
    ver_total = len(verification_results)
    ver_rate = ver_success / ver_total if ver_total > 0 else 0.0

    return EvaluationMetrics(
        accuracy=round(accuracy, 4),
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        false_positive_rate=round(fpr, 4),
        false_negative_rate=round(fnr, 4),
        formalization_success_rate=round(form_rate, 4),
        verification_success_rate=round(ver_rate, 4),
        total_examples=n,
        correct=correct,
        true_positives=tp,
        true_negatives=tn,
        false_positives=fp,
        false_negatives=fn,
        formalization_failures=form_total - form_success,
        errors=errors,
    )


def calculate_correction_metrics(
    ground_truth: List[str],
    initial_verdicts: List[str],
    final_verdicts: List[str],
    correction_triggered: List[bool],
    correction_rounds_list: List[int],
    formalization_errors: List[bool],  # True if initial formalization was genuinely flawed
) -> CorrectionMetrics:
    """
    Calculate scientific correction metrics:
    - Success Rate: fraction of triggered corrections resulting in correct final verdict
    - Precision: fraction of corrections where initial formalization was actually flawed
    - Recall: fraction of flawed formalizations that were corrected
    - Unnecessary Correction Rate: corrections triggered on already faithful formalizations
    - Avg Correction Rounds
    - Accuracy Before vs After
    """
    n = len(ground_truth)
    if n == 0:
        return CorrectionMetrics()

    initial_correct = sum(1 for gt, init in zip(ground_truth, initial_verdicts) if gt == init)
    final_correct = sum(1 for gt, fin in zip(ground_truth, final_verdicts) if gt == fin)

    acc_before = initial_correct / n
    acc_after = final_correct / n

    total_triggered = sum(1 for t in correction_triggered if t)
    rounds_sum = sum(r for t, r in zip(correction_triggered, correction_rounds_list) if t)
    avg_rounds = (rounds_sum / total_triggered) if total_triggered > 0 else 0.0

    # Successful corrections
    successful_corrections = 0
    warranted_corrections = 0
    unnecessary_corrections = 0

    for gt, fin, trig, is_flawed in zip(ground_truth, final_verdicts, correction_triggered, formalization_errors):
        if trig:
            if fin == gt:
                successful_corrections += 1
            if is_flawed:
                warranted_corrections += 1
            else:
                unnecessary_corrections += 1

    success_rate = (successful_corrections / total_triggered) if total_triggered > 0 else 0.0
    precision = (warranted_corrections / total_triggered) if total_triggered > 0 else 0.0

    total_flawed = sum(1 for f in formalization_errors if f)
    recall = (warranted_corrections / total_flawed) if total_flawed > 0 else 0.0
    unnecessary_rate = (unnecessary_corrections / total_triggered) if total_triggered > 0 else 0.0

    return CorrectionMetrics(
        correction_success_rate=round(success_rate, 4),
        correction_precision=round(precision, 4),
        correction_recall=round(recall, 4),
        unnecessary_correction_rate=round(unnecessary_rate, 4),
        avg_correction_rounds=round(avg_rounds, 2),
        accuracy_before_correction=round(acc_before, 4),
        accuracy_after_correction=round(acc_after, 4),
        total_corrected_attempts=total_triggered,
        total_warranted_corrections=warranted_corrections,
        total_unnecessary_corrections=unnecessary_corrections,
    )


def calculate_robustness_metrics(
    transform_types: List[str],
    base_verdicts: List[str],
    transformed_verdicts: List[str],
) -> RobustnessMetrics:
    """
    Calculate invariance consistency scores across logical transformation types.
    """
    if not transform_types:
        return RobustnessMetrics()

    by_type: Dict[str, List[bool]] = {}
    for t_type, b_v, t_v in zip(transform_types, base_verdicts, transformed_verdicts):
        if t_type not in by_type:
            by_type[t_type] = []
        by_type[t_type].append(b_v == t_v)

    def mean_rate(lst: List[bool]) -> float:
        return sum(lst) / len(lst) if lst else 0.0

    total_transforms = len(transform_types)
    overall = sum(1 for b_v, t_v in zip(base_verdicts, transformed_verdicts) if b_v == t_v) / total_transforms if total_transforms > 0 else 0.0

    return RobustnessMetrics(
        paraphrase_consistency=round(mean_rate(by_type.get("paraphrase", [])), 4),
        premise_reorder_consistency=round(mean_rate(by_type.get("premise_reorder", [])), 4),
        atom_rename_consistency=round(mean_rate(by_type.get("atom_rename", [])), 4),
        distractor_consistency=round(mean_rate(by_type.get("distractor", [])), 4),
        sentence_restructure_consistency=round(mean_rate(by_type.get("sentence_restructure", [])), 4),
        equivalent_wording_consistency=round(mean_rate(by_type.get("equivalent_wording", [])), 4),
        overall_robustness_score=round(overall, 4),
        total_transformations=total_transforms,
    )
