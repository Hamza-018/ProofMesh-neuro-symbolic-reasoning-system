"""
experiments/statistics — Statistical rigor suite for ProofMesh empirical evaluations.
"""
from experiments.statistics.bootstrap_ci import compute_bootstrap_ci
from experiments.statistics.mcnemar_test import run_mcnemar_test
from experiments.statistics.calibration import compute_ece, compute_brier_score

__all__ = [
    "compute_bootstrap_ci",
    "run_mcnemar_test",
    "compute_ece",
    "compute_brier_score",
]
