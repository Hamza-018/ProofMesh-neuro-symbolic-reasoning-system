"""
evaluator/evaluator.py — ProofMesh evaluation pipeline (Condition C).

Runs the full LLM + Z3 pipeline on a labeled dataset and measures
accuracy, precision, recall, F1, FPR, FNR, and formalization success rate.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import List

from app.services.proof_pipeline import ProofPipeline
from app.services.evaluator.metrics import calculate_metrics
from app.models.experiment import ExperimentExample, EvaluationMetrics

logger = logging.getLogger(__name__)


class ProofMeshEvaluator:
    """Evaluates the full ProofMesh pipeline (LLM + formal logic + Z3)."""

    def __init__(self):
        self._pipeline = ProofPipeline()

    async def evaluate_dataset(
        self,
        dataset: List[dict],
        timeout_ms: int = 5000,
    ) -> tuple[EvaluationMetrics, List[ExperimentExample]]:
        """
        Run ProofMesh on each item in the dataset and compute metrics.

        Dataset item schema:
            {
                "id": str,
                "argument": str,
                "ground_truth": "VALID" | "INVALID",
                "reasoning_pattern": str,
                "difficulty": str
            }

        Returns:
            (metrics, detailed_examples)
        """
        ground_truth_list = []
        predicted_list = []
        formalization_results = []
        verification_results = []
        examples = []

        for item in dataset:
            example_id = item.get("id", "unknown")
            argument = item.get("argument", "")
            gt = item.get("ground_truth", "UNKNOWN").upper()
            pattern = item.get("reasoning_pattern", "")
            difficulty = item.get("difficulty", "simple")

            logger.info(f"Evaluating [{example_id}] {pattern} ({difficulty})")

            try:
                result = await self._pipeline.verify(
                    argument=argument,
                    include_explanation=False,   # Skip for speed during eval
                    timeout_ms=timeout_ms,
                )

                status = result.verification.status.value
                form_success = result.formalization_success
                ver_success = status not in ("PARSING_ERROR", "UNSUPPORTED", "TIMEOUT", "UNKNOWN")

                # Map verification status to VALID/INVALID/UNKNOWN
                if status == "VALID":
                    pred = "VALID"
                elif status in ("INVALID", "CONTRADICTORY_PREMISES"):
                    pred = "INVALID"
                else:
                    pred = "UNKNOWN"

                ground_truth_list.append(gt)
                predicted_list.append(pred)
                formalization_results.append(form_success)
                verification_results.append(ver_success)

                examples.append(ExperimentExample(
                    id=example_id,
                    argument=argument,
                    ground_truth=gt,
                    reasoning_pattern=pattern,
                    difficulty=difficulty,
                    predicted=pred,
                    correct=(pred == gt),
                    formalization_success=form_success,
                    verification_status=status,
                ))

            except Exception as e:
                logger.error(f"Error evaluating [{example_id}]: {e}")
                ground_truth_list.append(gt)
                predicted_list.append("UNKNOWN")
                formalization_results.append(False)
                verification_results.append(False)
                examples.append(ExperimentExample(
                    id=example_id,
                    argument=argument,
                    ground_truth=gt,
                    reasoning_pattern=pattern,
                    difficulty=difficulty,
                    predicted="UNKNOWN",
                    correct=False,
                    formalization_success=False,
                    verification_status="ERROR",
                    error=str(e),
                ))

        metrics = calculate_metrics(
            ground_truth=ground_truth_list,
            predicted=predicted_list,
            formalization_results=formalization_results,
            verification_results=verification_results,
        )

        return metrics, examples
