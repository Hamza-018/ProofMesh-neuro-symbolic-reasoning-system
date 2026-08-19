"""API routes — /api/evaluate and /api/experiments"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException
from app.models.argument import VerifyRequest
from app.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()

# Resolve dataset and results paths relative to project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if (_PROJECT_ROOT / "backend").exists() or not (_PROJECT_ROOT / "experiments").exists():
    if (_PROJECT_ROOT.parent / "experiments").exists():
        _PROJECT_ROOT = _PROJECT_ROOT.parent

_DATASET_PATH = _PROJECT_ROOT / "experiments" / "datasets" / "argument_dataset.json"
_RESULTS_PATH = _PROJECT_ROOT / "experiments" / "results"


@router.get("/experiments", summary="Get stored experiment results")
async def get_experiments():
    """Return all stored experiment results from the results directory."""
    if not _RESULTS_PATH.exists():
        return {"experiments": [], "message": "No experiments run yet."}

    results = []
    for f in sorted(_RESULTS_PATH.glob("*.json")):
        try:
            with open(f) as fp:
                results.append(json.load(fp))
        except Exception as e:
            logger.warning(f"Could not read {f}: {e}")

    return {"experiments": results}


@router.post("/evaluate", summary="Run evaluation on the dataset")
async def run_evaluation(condition: str = "ALL", max_examples: int = 8):
    """
    Trigger live empirical evaluation on the benchmark dataset.

    condition: ALL (Runs Conditions A, B, C, D and saves artifacts), A, B, C, D
    """
    if not _DATASET_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Dataset not found at {_DATASET_PATH}. Run the experiment setup first."
        )

    try:
        from experiments.run_ablation import run_all_ablations
        summary = await run_all_ablations(max_examples=max_examples)
        return {
            "status": "success",
            "summary": summary.model_dump(),
            "message": f"Evaluated Conditions A, B, C, D across {max_examples} benchmark items.",
        }
    except Exception as e:
        logger.error(f"Live evaluation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Live evaluation error: {e}")
