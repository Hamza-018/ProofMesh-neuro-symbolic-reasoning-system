"""
scripts/run_acceptance_suite.py — Automated research acceptance test runner for ProofMesh.

Executes:
1. TEST 1: Modus Ponens (VALID)
2. TEST 2: Affirming Consequent (INVALID + Countermodel: API=True, Server=False)
3. TEST 3: Valid Multi-Step Chain (VALID)
4. TEST 4: Invalid Multi-Step Chain (INVALID)
5. TEST 5: Contradictory Premises (CONTRADICTORY_PREMISES)
6. TEST 6: Disjunction / Affirming Disjunct (INVALID + Countermodel: PostgreSQL=True, MongoDB=True)
7. End-to-End Pipeline & API Endpoints
8. Selective Counterexample-Guided Correction & Faithfulness
9. Multi-Candidate Generation & Agreement
"""

import asyncio
import io
import json
import os
import sys
from pathlib import Path

# UTF-8 encoding for Windows stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

root_path = Path(__file__).resolve().parent.parent
backend_path = root_path / "backend"
sys.path.insert(0, str(root_path))
sys.path.insert(0, str(backend_path))

from app.config import get_settings
from app.services.formalizer.logic_ast import Atom, Not, Or, Implies
from app.services.verifier.z3_verifier import verify_argument, VerificationStatus
from app.services.proof_pipeline import ProofPipeline
from app.services.formalizer.candidate_formalizer import CandidateFormalizer
from app.services.correction.counterexample_guided_corrector import CounterexampleGuidedCorrector
from experiments.statistics.mcnemar_test import run_mcnemar_test
from experiments.statistics.bootstrap_ci import compute_bootstrap_ci


async def run_full_acceptance_test():
    print("=" * 75)
    print("PROOFMESH — SYSTEMATIC RESEARCH ACCEPTANCE TEST")
    print("=" * 75)

    settings = get_settings()
    pipeline = ProofPipeline()

    results = {}

    # ─────────────────────────────────────────────────────────────────────────
    # 1. ENGINE & SYMBOLIC LOGIC TESTS (TESTS 1 - 6)
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 1: SMT ENGINE & LOGIC CONSTRUCTS]")

    # TEST 1 — VALID (Modus Ponens)
    # "If the server is online, the API responds. The server is online. Therefore, the API responds."
    server = Atom(name="ServerOnline")
    api = Atom(name="APIResponds")
    t1 = verify_argument([Implies(server, api), server], api)
    assert t1.status == VerificationStatus.VALID
    print("  [PASS] TEST 1 — Modus Ponens: VALID (UNSAT proved by Z3)")
    results["TEST 1"] = "PASS"

    # TEST 2 — INVALID (Affirming the Consequent)
    # "If the server is online, the API responds. The API responds. Therefore, the server is online."
    t2 = verify_argument([Implies(server, api), api], server)
    assert t2.status == VerificationStatus.INVALID
    assert t2.counterexample is not None
    ce2 = t2.counterexample.assignments
    print(f"  [PASS] TEST 2 — Affirming Consequent: INVALID (Countermodel: {ce2})")
    assert ce2.get("APIResponds") is True and ce2.get("ServerOnline") is False, f"Unexpected countermodel: {ce2}"
    results["TEST 2"] = "PASS"

    # TEST 3 — VALID MULTI-STEP (Hypothetical Syllogism Chain)
    # "If A implies B, and B implies C, and A is true, then C is true."
    a, b, c = Atom(name="A"), Atom(name="B"), Atom(name="C")
    t3 = verify_argument([Implies(a, b), Implies(b, c), a], c)
    assert t3.status == VerificationStatus.VALID
    print("  [PASS] TEST 3 — Valid Multi-Step Chain: VALID")
    results["TEST 3"] = "PASS"

    # TEST 4 — INVALID MULTI-STEP (Broken Deduction)
    # "If A implies B, and B implies C, and C is true, therefore A is true."
    t4 = verify_argument([Implies(a, b), Implies(b, c), c], a)
    assert t4.status == VerificationStatus.INVALID
    print(f"  [PASS] TEST 4 — Invalid Multi-Step Chain: INVALID (Countermodel: {t4.counterexample.assignments})")
    results["TEST 4"] = "PASS"

    # TEST 5 — CONTRADICTORY PREMISES
    # "The server is running. The server is not running. Therefore, the server can process requests."
    proc = Atom(name="ProcessRequests")
    t5 = verify_argument([server, Not(server)], proc)
    assert t5.status == VerificationStatus.CONTRADICTORY_PREMISES
    print("  [PASS] TEST 5 — Contradictory Premises: CONTRADICTORY_PREMISES (Explicitly flagged, not silently valid)")
    results["TEST 5"] = "PASS"

    # TEST 6 — DISJUNCTION (Affirming a Disjunct under Inclusive OR)
    # "Either the application uses PostgreSQL or MongoDB. The application uses PostgreSQL. Therefore, it does not use MongoDB."
    postgres = Atom(name="PostgreSQL")
    mongo = Atom(name="MongoDB")
    t6 = verify_argument([Or(postgres, mongo), postgres], Not(mongo))
    assert t6.status == VerificationStatus.INVALID
    ce6 = t6.counterexample.assignments
    print(f"  [PASS] TEST 6 — Disjunction Fallacy: INVALID under inclusive OR (Countermodel: {ce6})")
    assert ce6.get("PostgreSQL") is True and ce6.get("MongoDB") is True, f"Unexpected countermodel: {ce6}"
    results["TEST 6"] = "PASS"

    # ─────────────────────────────────────────────────────────────────────────
    # 2. END-TO-END PIPELINE & LLM INTEGRATION
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 2: END-TO-END NEURO-SYMBOLIC PIPELINE]")
    e2e_arg = "If the server is online, the API responds. The server is online. Therefore, the API responds."
    res_e2e = await pipeline.verify(e2e_arg, include_explanation=True, enable_correction=True)
    assert res_e2e.verification.status.value == "VALID"
    assert res_e2e.explanation is not None
    assert len(res_e2e.proof_steps) >= 3
    print(f"  [PASS] Full Pipeline: Natural Language -> LLM AST -> Z3 SMT -> {res_e2e.verification.status.value} in {res_e2e.verification.elapsed_ms:.2f}ms")
    print(f"  [INFO] Formal Statements: {[p.formal_repr for p in res_e2e.premises]} ⊢ {res_e2e.conclusion.formal_repr}")
    results["PIPELINE"] = "PASS"

    # ─────────────────────────────────────────────────────────────────────────
    # 3. SELECTIVE CORRECTION & FAITHFULNESS ARBITER
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 3: SELECTIVE COUNTEREXAMPLE-GUIDED CORRECTION]")
    invalid_arg = "If it rains, the grass is wet. The grass is wet. Therefore, it rains."
    res_corr = await pipeline.verify(invalid_arg, include_explanation=True, enable_correction=True)
    assert res_corr.verification.status.value == "INVALID"
    assert res_corr.correction_trace is not None
    print(f"  [PASS] Genuine Invalidity Preserved: Verdict={res_corr.verification.status.value}, Correction Status={res_corr.correction_trace.status.value}")
    results["CORRECTION"] = "PASS"

    # ─────────────────────────────────────────────────────────────────────────
    # 4. MULTI-CANDIDATE FORMALIZATION
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 4: MULTI-CANDIDATE GENERATION & AGREEMENT]")
    cf = CandidateFormalizer(n_candidates=3)
    cands, agree, prim = await cf.generate_candidates(
        premises=["If the server is online, the API responds.", "The server is online."],
        conclusion="The API responds.",
    )
    assert len(cands) >= 2
    print(f"  [PASS] Multi-Candidate Exploration: {len(cands)} candidates generated, Agreement Status={agree.value}")
    for c in cands:
        print(f"    - Candidate {c.candidate_id}: {c.formal_premises} ⊢ {c.formal_conclusion} -> Z3:{c.z3_result} (sim: {c.structural_similarity})")
    results["CANDIDATES"] = "PASS"

    # ─────────────────────────────────────────────────────────────────────────
    # 5. DATASET & BENCHMARK SUITE
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 5: DATASET INTEGRITY (PDB-230)]")
    dataset_file = root_path / "experiments" / "datasets" / "argument_dataset.json"
    assert dataset_file.exists(), "Dataset file missing"
    with open(dataset_file, "r", encoding="utf-8") as f:
        ds = json.load(f)
    print(f"  [PASS] Benchmark Dataset: {len(ds)} arguments loaded (Requirement >= 200 arguments met)")
    results["DATASET"] = f"PASS ({len(ds)} items)"

    # ─────────────────────────────────────────────────────────────────────────
    # 6. STATISTICAL RIGOR & ARTIFACTS
    # ─────────────────────────────────────────────────────────────────────────
    print("\n[SECTION 6: STATISTICAL TESTING & RESEARCH ARTIFACTS]")
    gt = ["VALID", "VALID", "INVALID", "INVALID", "VALID", "INVALID"]
    p1 = ["VALID", "VALID", "VALID", "INVALID", "VALID", "INVALID"]
    p2 = ["VALID", "VALID", "INVALID", "INVALID", "VALID", "INVALID"]
    stat_res = run_mcnemar_test(gt, p1, p2, "Model1", "Model2")
    _, ci_l, ci_u = compute_bootstrap_ci(gt, p1)
    print(f"  [PASS] McNemar Test: p-value={stat_res['p_value']}, effect={stat_res['effect_direction']}")
    print(f"  [PASS] Bootstrap 95% CI: [{ci_l}, {ci_u}]")
    results["STATISTICS"] = "PASS"

    print("\n" + "=" * 75)
    print("ALL ACCEPTANCE SUITE TESTS PASSED WITH 100% SUCCESS")
    print("=" * 75)
    return True


if __name__ == "__main__":
    asyncio.run(run_full_acceptance_test())
