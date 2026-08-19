"""
experiments/run_robustness.py — Evaluates system stability under logical transformations.

Outputs:
    experiments/results/robustness_results.csv
    experiments/results/robustness_summary.json
"""

from __future__ import annotations

import asyncio
import csv
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

root_path = Path(__file__).resolve().parent.parent
backend_path = root_path / "backend"
sys.path.insert(0, str(backend_path))
sys.path.insert(0, str(root_path))

from app.services.evaluator.baseline import BaselinePredictor
from app.services.proof_pipeline import ProofPipeline
from app.services.evaluator.metrics import calculate_robustness_metrics

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger(__name__)

ROBUSTNESS_DATASET = root_path / "experiments" / "datasets" / "robustness_dataset.json"
RESULTS_DIR = root_path / "experiments" / "results"


async def run_robustness_experiments(max_examples: Optional[int] = None):
    """Run robustness benchmarks across conditions A, C, and D."""
    if not ROBUSTNESS_DATASET.exists():
        raise FileNotFoundError(f"Robustness dataset not found at {ROBUSTNESS_DATASET}")

    with open(ROBUSTNESS_DATASET, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    items = dataset[:max_examples] if max_examples else dataset
    logger.info(f"Running robustness evaluation on {len(items)} cases...")

    pipeline = ProofPipeline()
    baseline_a = BaselinePredictor()

    results_table: List[Dict[str, Any]] = []

    transform_types: List[str] = []
    base_gts: List[str] = []
    preds_a: List[str] = []
    preds_c: List[str] = []
    preds_d: List[str] = []

    for item in items:
        t_id = item["id"]
        t_type = item["transform_type"]
        arg_text = item["argument"]
        gt = item["ground_truth"].strip().upper()
        is_invariant = item.get("is_logically_invariant", True)

        # Condition A
        res_a = await baseline_a.predict(arg_text)
        pred_a = res_a.get("verdict", "UNKNOWN")

        # Condition C (ProofMesh)
        res_c = await pipeline.verify(arg_text, include_explanation=False, enable_correction=False)
        pred_c = "VALID" if res_c.verification.is_valid else "INVALID"

        # Condition D (Enhanced ProofMesh)
        res_d = await pipeline.verify(arg_text, include_explanation=False, enable_correction=True)
        pred_d = "VALID" if res_d.verification.is_valid else "INVALID"

        transform_types.append(t_type)
        base_gts.append(gt)
        preds_a.append(pred_a)
        preds_c.append(pred_c)
        preds_d.append(pred_d)

        results_table.append({
            "id": t_id,
            "base_id": item.get("base_id", ""),
            "transform_type": t_type,
            "is_invariant": is_invariant,
            "ground_truth": gt,
            "pred_a_llm_only": pred_a,
            "pred_c_proofmesh": pred_c,
            "pred_d_enhanced": pred_d,
            "correct_a": (pred_a == gt),
            "correct_c": (pred_c == gt),
            "correct_d": (pred_d == gt),
            "argument": arg_text,
        })
        await asyncio.sleep(2.0)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Export detailed CSV
    csv_file = RESULTS_DIR / "robustness_results.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id", "base_id", "transform_type", "is_invariant", "ground_truth",
            "pred_a", "pred_c", "pred_d", "correct_a", "correct_c", "correct_d", "argument"
        ])
        for row in results_table:
            writer.writerow([
                row["id"], row["base_id"], row["transform_type"], row["is_invariant"],
                row["ground_truth"], row["pred_a_llm_only"], row["pred_c_proofmesh"],
                row["pred_d_enhanced"], row["correct_a"], row["correct_c"], row["correct_d"],
                row["argument"]
            ])

    # 2. Compute robustness invariance scores
    rob_metrics_a = calculate_robustness_metrics(transform_types, base_gts, preds_a)
    rob_metrics_c = calculate_robustness_metrics(transform_types, base_gts, preds_c)
    rob_metrics_d = calculate_robustness_metrics(transform_types, base_gts, preds_d)

    summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_test_cases": len(items),
        "condition_a_llm_only": rob_metrics_a.model_dump(),
        "condition_c_proofmesh": rob_metrics_c.model_dump(),
        "condition_d_enhanced": rob_metrics_d.model_dump(),
    }

    with open(RESULTS_DIR / "robustness_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info(f"Robustness evaluation complete. Results saved to {RESULTS_DIR}")
    return summary


if __name__ == "__main__":
    asyncio.run(run_robustness_experiments())
