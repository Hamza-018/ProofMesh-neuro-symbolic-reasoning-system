#!/usr/bin/env python3
"""
experiments/run_evaluation.py
─────────────────────────────
Run ProofMesh (Condition C) evaluation on the full argument dataset.

Usage:
    cd backend
    python ../experiments/run_evaluation.py

Outputs results to experiments/results/proofmesh_eval_<timestamp>.json
and prints a summary table.

ALL RESULTS come from actual pipeline execution.
No fabrication. No hardcoding.
"""

import asyncio
import json
import os
import sys
import datetime
from pathlib import Path

# Ensure backend is on the path
BACKEND_DIR = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv(BACKEND_DIR / ".env")
except ImportError:
    pass

DATASET_PATH = Path(__file__).parent / "datasets" / "argument_dataset.json"
RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)


async def main():
    from app.services.evaluator.evaluator import ProofMeshEvaluator

    print("=" * 70)
    print("ProofMesh Evaluation — Condition C: LLM + Formal Logic + Z3")
    print("=" * 70)

    with open(DATASET_PATH) as f:
        dataset = json.load(f)
    print(f"Dataset loaded: {len(dataset)} examples")

    evaluator = ProofMeshEvaluator()

    print("\nRunning evaluation (this calls the LLM API)…")
    metrics, examples = await evaluator.evaluate_dataset(dataset, timeout_ms=8000)

    # ── Print Results Table ───────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("EVALUATION RESULTS — ProofMesh (Condition C)")
    print("=" * 70)
    print(f"  Total examples:           {metrics.total_examples}")
    print(f"  Correct predictions:      {metrics.correct}")
    print(f"  Accuracy:                 {metrics.accuracy:.4f} ({metrics.accuracy*100:.1f}%)")
    print(f"  Precision:                {metrics.precision:.4f}")
    print(f"  Recall:                   {metrics.recall:.4f}")
    print(f"  F1 Score:                 {metrics.f1:.4f}")
    print(f"  False Positive Rate:      {metrics.false_positive_rate:.4f}")
    print(f"  False Negative Rate:      {metrics.false_negative_rate:.4f}")
    print(f"  Formalization Success:    {metrics.formalization_success_rate:.4f} ({metrics.formalization_success_rate*100:.1f}%)")
    print(f"  Verification Success:     {metrics.verification_success_rate:.4f} ({metrics.verification_success_rate*100:.1f}%)")
    print(f"  TP/TN/FP/FN:             {metrics.true_positives}/{metrics.true_negatives}/{metrics.false_positives}/{metrics.false_negatives}")
    print(f"  Errors:                   {metrics.errors}")
    print(f"  Formalization failures:   {metrics.formalization_failures}")

    # ── Error Analysis ────────────────────────────────────────────────────
    print("\n── Error Analysis ──")
    failed = [e for e in examples if not e.correct]
    for ex in failed[:10]:  # Show first 10 failures
        print(f"  [{ex.id}] GT={ex.ground_truth}, Pred={ex.predicted}, "
              f"Pattern={ex.reasoning_pattern}, Status={ex.verification_status}")
        if ex.error:
            print(f"         Error: {ex.error[:80]}")

    # ── Save Results ──────────────────────────────────────────────────────
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    result_file = RESULTS_DIR / f"proofmesh_condition_C_{timestamp}.json"

    result_data = {
        "condition": "C",
        "description": "LLM + Formal Logic + Z3 (ProofMesh Full Pipeline)",
        "timestamp": timestamp,
        "dataset_size": len(dataset),
        "metrics": metrics.model_dump(),
        "examples": [e.model_dump() for e in examples],
    }

    with open(result_file, "w") as f:
        json.dump(result_data, f, indent=2)
    print(f"\nResults saved to: {result_file}")

    return result_data


if __name__ == "__main__":
    asyncio.run(main())
