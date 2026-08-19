"""
experiments/statistics/mcnemar_test.py — Paired McNemar Test for comparing model conditions.

Computes exact binomial p-value (for small b+c) or continuity-corrected Chi-square statistic.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple


def _comb(n: int, k: int) -> int:
    return math.comb(n, k)


def _exact_binomial_p_value(b: int, c: int) -> float:
    """Exact two-tailed binomial test for McNemar when b+c < 25."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Sum of binomial probabilities from 0 to k with p=0.5
    prob_sum = sum(_comb(n, i) * (0.5 ** n) for i in range(k + 1))
    return min(1.0, 2.0 * prob_sum)


def _chi2_sf_1df(x: float) -> float:
    """Survival function (p-value) of Chi^2 distribution with 1 degree of freedom."""
    if x <= 0:
        return 1.0
    # For 1 d.f., P(Chi^2 > x) = 2 * (1 - Phi(sqrt(x))) = erfc(sqrt(x)/sqrt(2))
    return math.erfc(math.sqrt(x) / math.sqrt(2))


def run_mcnemar_test(
    ground_truth: List[str],
    pred_cond1: List[str],
    pred_cond2: List[str],
    name1: str = "Condition_1",
    name2: str = "Condition_2",
) -> Dict[str, any]:
    """
    Run paired McNemar significance test between two condition prediction arrays.

    Returns dictionary with:
        b (cond1 correct, cond2 incorrect)
        c (cond1 incorrect, cond2 correct)
        statistic
        p_value
        significant_at_05
        effect_direction
    """
    assert len(ground_truth) == len(pred_cond1) == len(pred_cond2), "Array size mismatch"
    n = len(ground_truth)

    a = b = c = d = 0
    for gt, p1, p2 in zip(ground_truth, pred_cond1, pred_cond2):
        c1_correct = (p1 == gt)
        c2_correct = (p2 == gt)

        if c1_correct and c2_correct:
            a += 1
        elif c1_correct and not c2_correct:
            b += 1
        elif not c1_correct and c2_correct:
            c += 1
        else:
            d += 1

    discordant = b + c

    if discordant == 0:
        statistic = 0.0
        p_val = 1.0
    elif discordant < 25:
        statistic = float(abs(b - c))
        p_val = _exact_binomial_p_value(b, c)
    else:
        # Edwards continuity-corrected chi-square
        statistic = ((abs(b - c) - 1.0) ** 2) / float(discordant)
        p_val = _chi2_sf_1df(statistic)

    if b > c:
        direction = f"{name1} > {name2}"
    elif c > b:
        direction = f"{name2} > {name1}"
    else:
        direction = "TIE"

    return {
        "comparison": f"{name1}_vs_{name2}",
        "sample_size": n,
        "contingency_table": {"a_both_correct": a, "b_c1_only": b, "c_c2_only": c, "d_both_incorrect": d},
        "statistic": round(statistic, 4),
        "p_value": round(p_val, 6),
        "significant_at_05": p_val < 0.05,
        "effect_direction": direction,
    }
