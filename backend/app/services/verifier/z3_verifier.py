"""
z3_verifier.py — Symbolic verification engine using Z3.

Central verification strategy:
    Given premises P1, P2, ..., Pn and conclusion C,
    check satisfiability of:  P1 ∧ P2 ∧ ... ∧ Pn ∧ ¬C

    If UNSAT  → conclusion is logically entailed  → VALID
    If SAT    → conclusion is NOT entailed        → INVALID
               (the SAT model is a counterexample)

The verifier is also used to check:
    - Contradictory premises (P1 ∧ ... ∧ Pn is UNSAT by itself)
    - Individual step entailment for step-level analysis

This module NEVER calls an LLM. It is a pure symbolic layer.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import z3

from app.services.formalizer.logic_ast import LogicNode, collect_atoms
from app.services.formalizer.ast_to_z3 import ASTToZ3Converter, nodes_to_z3


class VerificationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    CONTRADICTORY_PREMISES = "CONTRADICTORY_PREMISES"
    PARSING_ERROR = "PARSING_ERROR"
    UNSUPPORTED = "UNSUPPORTED"
    TIMEOUT = "TIMEOUT"
    UNKNOWN = "UNKNOWN"


@dataclass
class CounterExample:
    """A satisfying assignment that makes premises true and conclusion false."""
    assignments: Dict[str, bool]  # variable_name → truth value

    def to_readable(self) -> str:
        parts = []
        for name, val in sorted(self.assignments.items()):
            parts.append(f"{name} = {'True' if val else 'False'}")
        return ", ".join(parts)


@dataclass
class VerificationResult:
    status: VerificationStatus
    is_valid: bool
    premises_satisfiable: bool
    counterexample: Optional[CounterExample] = None
    elapsed_ms: float = 0.0
    error_message: Optional[str] = None
    z3_result_raw: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "is_valid": self.is_valid,
            "premises_satisfiable": self.premises_satisfiable,
            "counterexample": (
                self.counterexample.assignments if self.counterexample else None
            ),
            "counterexample_readable": (
                self.counterexample.to_readable() if self.counterexample else None
            ),
            "elapsed_ms": round(self.elapsed_ms, 3),
            "error_message": self.error_message,
            "z3_result_raw": self.z3_result_raw,
        }


def _extract_counterexample(
    model: z3.ModelRef,
    bool_vars: Dict[str, z3.BoolRef]
) -> CounterExample:
    """Extract truth value assignments from a Z3 model."""
    assignments: Dict[str, bool] = {}
    for name, var in bool_vars.items():
        try:
            val = model.eval(var, model_completion=True)
            assignments[name] = bool(z3.is_true(val))
        except Exception:
            assignments[name] = False  # default if Z3 can't evaluate
    return CounterExample(assignments=assignments)


def verify_argument(
    premises: List[LogicNode],
    conclusion: LogicNode,
    timeout_ms: int = 5000,
) -> VerificationResult:
    """
    Verify whether premises ⊨ conclusion.

    Strategy:
        Check SAT of: premises ∧ ¬conclusion
        UNSAT → VALID
        SAT   → INVALID (model is a counterexample)

    Also performs a preliminary check for contradictory premises.
    """
    t_start = time.perf_counter()

    if not premises:
        return VerificationResult(
            status=VerificationStatus.PARSING_ERROR,
            is_valid=False,
            premises_satisfiable=False,
            error_message="No premises provided.",
            elapsed_ms=0.0,
        )

    try:
        # Convert all nodes to Z3 using a shared variable pool
        all_nodes = premises + [conclusion]
        z3_exprs, converter = nodes_to_z3(all_nodes)
        bool_vars = converter.get_bool_vars()

        z3_premises = z3_exprs[: len(premises)]
        z3_conclusion = z3_exprs[len(premises)]

        # --- Step 1: Check if premises themselves are satisfiable ---
        solver_premises = z3.Solver()
        solver_premises.set("timeout", timeout_ms)
        for p in z3_premises:
            solver_premises.add(p)

        prem_result = solver_premises.check()
        premises_sat = prem_result == z3.sat

        if prem_result == z3.unsat:
            elapsed = (time.perf_counter() - t_start) * 1000
            return VerificationResult(
                status=VerificationStatus.CONTRADICTORY_PREMISES,
                is_valid=False,
                premises_satisfiable=False,
                elapsed_ms=elapsed,
                z3_result_raw="premises-unsat",
                error_message=(
                    "The premises are contradictory: they cannot all be true simultaneously. "
                    "Any conclusion can be derived from contradictory premises (ex falso quodlibet)."
                ),
            )
        elif prem_result == z3.unknown:
            elapsed = (time.perf_counter() - t_start) * 1000
            return VerificationResult(
                status=VerificationStatus.TIMEOUT,
                is_valid=False,
                premises_satisfiable=False,
                elapsed_ms=elapsed,
                error_message="Z3 timed out while checking premise satisfiability.",
            )

        # --- Step 2: Check premises ∧ ¬conclusion ---
        solver_main = z3.Solver()
        solver_main.set("timeout", timeout_ms)
        for p in z3_premises:
            solver_main.add(p)
        solver_main.add(z3.Not(z3_conclusion))

        result = solver_main.check()
        elapsed = (time.perf_counter() - t_start) * 1000

        if result == z3.unsat:
            # Premises ∧ ¬Conclusion is UNSAT → conclusion is entailed
            return VerificationResult(
                status=VerificationStatus.VALID,
                is_valid=True,
                premises_satisfiable=premises_sat,
                elapsed_ms=elapsed,
                z3_result_raw="unsat",
            )

        elif result == z3.sat:
            # SAT → found a counterexample where premises hold but conclusion is false
            model = solver_main.model()
            counterexample = _extract_counterexample(model, bool_vars)
            return VerificationResult(
                status=VerificationStatus.INVALID,
                is_valid=False,
                premises_satisfiable=premises_sat,
                counterexample=counterexample,
                elapsed_ms=elapsed,
                z3_result_raw="sat",
            )

        else:  # unknown / timeout
            return VerificationResult(
                status=VerificationStatus.TIMEOUT,
                is_valid=False,
                premises_satisfiable=premises_sat,
                elapsed_ms=elapsed,
                z3_result_raw="unknown",
                error_message="Z3 timed out or returned unknown.",
            )

    except z3.Z3Exception as e:
        elapsed = (time.perf_counter() - t_start) * 1000
        return VerificationResult(
            status=VerificationStatus.UNSUPPORTED,
            is_valid=False,
            premises_satisfiable=False,
            elapsed_ms=elapsed,
            error_message=f"Z3 exception: {e}",
        )
    except Exception as e:
        elapsed = (time.perf_counter() - t_start) * 1000
        return VerificationResult(
            status=VerificationStatus.PARSING_ERROR,
            is_valid=False,
            premises_satisfiable=False,
            elapsed_ms=elapsed,
            error_message=f"Unexpected error: {e}",
        )


def check_tautology(formula: LogicNode, timeout_ms: int = 5000) -> bool:
    """Return True if formula is a tautology (true in all interpretations)."""
    z3_exprs, _ = nodes_to_z3([formula])
    solver = z3.Solver()
    solver.set("timeout", timeout_ms)
    solver.add(z3.Not(z3_exprs[0]))
    return solver.check() == z3.unsat


def check_satisfiable(formula: LogicNode, timeout_ms: int = 5000) -> bool:
    """Return True if formula is satisfiable."""
    z3_exprs, _ = nodes_to_z3([formula])
    solver = z3.Solver()
    solver.set("timeout", timeout_ms)
    solver.add(z3_exprs[0])
    return solver.check() == z3.sat
