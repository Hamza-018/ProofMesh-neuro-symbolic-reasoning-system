"""
scripts/run_benchmark_eval.py — Runs empirical evaluations on benchmark sample.
"""
import asyncio
import sys
from pathlib import Path

root_path = Path(__file__).resolve().parent.parent
backend_path = root_path / "backend"
sys.path.insert(0, str(root_path))
sys.path.insert(0, str(backend_path))

from experiments.run_ablation import run_all_ablations
from experiments.run_robustness import run_robustness_experiments


async def main():
    print("[*] Running Ablations across Conditions A, B, C, D...")
    await run_all_ablations(max_examples=12)
    print("[*] Running Robustness suite...")
    await run_robustness_experiments(max_examples=12)
    print("[*] Evaluation complete!")


if __name__ == "__main__":
    asyncio.run(main())
