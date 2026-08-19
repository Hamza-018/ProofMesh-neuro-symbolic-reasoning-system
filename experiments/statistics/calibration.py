"""
experiments/statistics/calibration.py — Model confidence calibration metrics (ECE, Brier score).
"""

from __future__ import annotations

from typing import List, Tuple


def compute_ece(
    ground_truth: List[str],
    predictions: List[str],
    confidences: List[float],
    n_bins: int = 10,
) -> float:
    """
    Compute Expected Calibration Error (ECE).
    """
    n = len(ground_truth)
    if n == 0 or len(confidences) != n:
        return 0.0

    accuracies = [1.0 if gt == pred else 0.0 for gt, pred in zip(ground_truth, predictions)]

    bin_boundaries = [i / float(n_bins) for i in range(n_bins + 1)]
    ece = 0.0

    for i in range(n_bins):
        bin_lower = bin_boundaries[i]
        bin_upper = bin_boundaries[i + 1]

        # Items in this bin
        bin_indices = [
            j for j, conf in enumerate(confidences)
            if (bin_lower <= conf < bin_upper) or (i == n_bins - 1 and conf == bin_upper)
        ]

        if not bin_indices:
            continue

        bin_size = len(bin_indices)
        bin_acc = sum(accuracies[j] for j in bin_indices) / bin_size
        bin_conf = sum(confidences[j] for j in bin_indices) / bin_size

        ece += (bin_size / n) * abs(bin_acc - bin_conf)

    return round(ece, 4)


def compute_brier_score(
    ground_truth: List[str],
    predictions: List[str],
    confidences: List[float],
) -> float:
    """
    Compute Brier Score: Mean squared error of confidence probability vs correctness indicator.
    Lower is better (0.0 = perfect calibration).
    """
    n = len(ground_truth)
    if n == 0 or len(confidences) != n:
        return 0.0

    squared_errors = []
    for gt, pred, conf in zip(ground_truth, predictions, confidences):
        y_true = 1.0 if gt == pred else 0.0
        p_pred = max(0.0, min(1.0, float(conf)))
        squared_errors.append((p_pred - y_true) ** 2)

    return round(sum(squared_errors) / n, 4)
