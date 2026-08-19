"""
experiments/statistics/bootstrap_ci.py — Non-parametric bootstrap confidence intervals.

Calculates 95% percentile bootstrap confidence intervals for classification metrics
(Accuracy, F1, Precision, Recall) using B resamples.
"""

from __future__ import annotations

import random
from typing import Callable, List, Tuple


def _accuracy_score(y_true: List[str], y_pred: List[str]) -> float:
    if not y_true:
        return 0.0
    return sum(1 for yt, yp in zip(y_true, y_pred) if yt == yp) / len(y_true)


def _f1_score(y_true: List[str], y_pred: List[str]) -> float:
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == "VALID" and yp == "VALID")
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != "VALID" and yp == "VALID")
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == "VALID" and yp != "VALID")
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    return (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0


def compute_bootstrap_ci(
    ground_truth: List[str],
    predictions: List[str],
    metric: str = "accuracy",
    n_bootstraps: int = 2000,
    confidence_level: float = 0.95,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """
    Compute point estimate and [lower, upper] bootstrap confidence interval.

    Returns:
        (point_estimate, ci_lower, ci_upper)
    """
    n = len(ground_truth)
    if n == 0:
        return 0.0, 0.0, 0.0

    score_fn: Callable[[List[str], List[str]], float]
    if metric.lower() == "f1":
        score_fn = _f1_score
    else:
        score_fn = _accuracy_score

    point_est = score_fn(ground_truth, predictions)

    rng = random.Random(seed)
    bootstrap_scores: List[float] = []

    for _ in range(n_bootstraps):
        indices = [rng.randint(0, n - 1) for _ in range(n)]
        b_gt = [ground_truth[i] for i in indices]
        b_pred = [predictions[i] for i in indices]
        bootstrap_scores.append(score_fn(b_gt, b_pred))

    bootstrap_scores.sort()
    alpha = 1.0 - confidence_level
    lower_idx = int((alpha / 2.0) * n_bootstraps)
    upper_idx = int((1.0 - (alpha / 2.0)) * n_bootstraps) - 1

    ci_lower = bootstrap_scores[max(0, lower_idx)]
    ci_upper = bootstrap_scores[min(len(bootstrap_scores) - 1, upper_idx)]

    return round(point_est, 4), round(ci_lower, 4), round(ci_upper, 4)
