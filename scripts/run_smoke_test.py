"""
scripts/run_smoke_test.py — Fast sanity and smoke verification suite.

Verifies:
1. Modus Ponens -> VALID
2. Affirming Consequent -> INVALID + Counterexample
3. Contradictory Premises -> CONTRADICTORY_PREMISES
4. Disjunctive Syllogism -> VALID
5. AST building and Z3 translation
6. Configuration health check (without exposing keys)
7. End-to-end pipeline with selective correction
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

root_path = Path(__file__).resolve().parent.parent
backend_path = root_path / "backend"
sys.path.insert(0, str(backend_path))
sys.path.insert(0, str(root_path))

from app.config import get_settings
from app.services.formalizer.logic_ast import Atom, Not, Or, Implies
from app.services.verifier.z3_verifier import verify_argument, VerificationStatus
from app.services.proof_pipeline import ProofPipeline


async def run_smoke_tests() -> bool:
    print("=" * 60)
    print("PROOFMESH RESEARCH-GRADE SMOKE TEST")
    print("=" * 60)

    settings = get_settings()
    print(f"[*] API Key status: {'CONFIGURED' if settings.key_is_set else 'MISSING'}")
    print(f"[*] LLM Provider: {settings.llm_provider} (model: {settings.llm_model})")
    print(f"[*] Z3 Timeout: {settings.z3_timeout_ms} ms\n")

    # 1. Pure Symbolic: Modus Ponens (Valid)
    p = Atom(name="P")
    q = Atom(name="Q")
    v1 = verify_argument([Implies(p, q), p], q)
    assert v1.status == VerificationStatus.VALID, f"Modus Ponens failed: {v1.status}"
    print("  [PASS] 1. Modus Ponens -> VALID")

    # 2. Pure Symbolic: Affirming Consequent (Invalid)
    v2 = verify_argument([Implies(p, q), q], p)
    assert v2.status == VerificationStatus.INVALID, f"Affirming Consequent failed: {v2.status}"
    assert v2.counterexample is not None, "Counterexample missing for invalid argument"
    print(f"  [PASS] 2. Affirming Consequent -> INVALID (Countermodel: {v2.counterexample.assignments})")

    # 3. Pure Symbolic: Contradictory Premises
    v3 = verify_argument([p, Not(p)], q)
    assert v3.status == VerificationStatus.CONTRADICTORY_PREMISES, f"Contradiction failed: {v3.status}"
    print("  [PASS] 3. Contradictory Premises -> CONTRADICTORY_PREMISES")

    # 4. Pure Symbolic: Disjunctive Syllogism
    v4 = verify_argument([Or(p, q), Not(p)], q)
    assert v4.status == VerificationStatus.VALID, f"Disjunctive Syllogism failed: {v4.status}"
    print("  [PASS] 4. Disjunctive Syllogism -> VALID")

    # 5. Live Pipeline Verification (if API key is set)
    if settings.key_is_set:
        print("\n[*] Testing live end-to-end pipeline with LLM...")
        pipeline = ProofPipeline()
        mp_arg = "If the temperature drops below zero, the lake freezes. The temperature is below zero. Therefore, the lake freezes."
        res = await pipeline.verify(mp_arg, include_explanation=True, enable_correction=True)
        assert res.verification.status.value == "VALID", f"Live pipeline failed: {res.verification.status}"
        assert res.explanation is not None, "Explanation generation failed"
        print(f"  [PASS] 5. Live Pipeline (Modus Ponens) -> VALID (Z3 elapsed: {res.verification.elapsed_ms:.2f}ms)")

        ac_arg = "If it rains, the grass is wet. The grass is wet. Therefore, it rains."
        res_ac = await pipeline.verify(ac_arg, include_explanation=True, enable_correction=True)
        assert res_ac.verification.status.value == "INVALID", f"Live pipeline failed: {res_ac.verification.status}"
        print(f"  [PASS] 6. Live Pipeline (Affirming Consequent) -> INVALID (Correction status: {res_ac.correction_trace.status.value if res_ac.correction_trace else 'N/A'})")
    else:
        print("\n[!] OPENAI_API_KEY is not configured; skipping live LLM pipeline tests.")

    print("\n" + "=" * 60)
    print("ALL SMOKE TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = asyncio.run(run_smoke_tests())
    sys.exit(0 if success else 1)
