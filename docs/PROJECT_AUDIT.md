# ProofMesh — System Architecture & Research Readiness Audit

## 1. Executive Summary
This audit inspects the existing ProofMesh codebase prior to executing the research-grade enhancement. ProofMesh currently possesses a functional neuro-symbolic verification core that translates natural language arguments into a propositional Logic AST, verifies the AST via the Z3 SMT solver, detects structural fallacies, computes step-level entailing interpretations, generates explanations, and visualizes the reasoning graph in React Flow.

---

## 2. Component Inventory & Operational Status

| Subsystem | Key Files | Operational Status | Symbolic Authority |
|---|---|---|---|
| **Logic AST & Representation** | `backend/app/services/formalizer/logic_ast.py` | 🟢 Verified (38 unit tests pass) | Pure symbolic dataclasses (`Atom`, `Not`, `And`, `Or`, `Implies`, `Iff`, `Contradiction`, `Tautology`). |
| **AST-to-Z3 Translation** | `backend/app/services/formalizer/ast_to_z3.py` | 🟢 Verified | Isolated translation boundary creating Z3 Bool expressions. |
| **Z3 Verification Engine** | `backend/app/services/verifier/z3_verifier.py` | 🟢 Verified | Solves `premises ∧ ¬conclusion` for SAT/UNSAT, extracts countermodels. |
| **Step-Level Verifier** | `backend/app/services/verifier/step_verifier.py` | 🟢 Verified | Evaluates cumulative premise entailment per step. |
| **Fallacy Detector** | `backend/app/services/fallacy/fallacy_detector.py` | 🟢 Verified | Detects affirming consequent, denying antecedent, circular reasoning, contradictory premises. |
| **LLM Interface & Client** | `backend/app/services/parser/llm_client.py` | 🟢 Verified (OpenAI & Groq compatible) | Configurable base URL, temperature control, lazy client instantiation. |
| **Pipeline Orchestrator** | `backend/app/services/proof_pipeline.py` | 🟢 Verified | Wires parsing, formalization, Z3 solving, step verification, fallacy detection, and graph generation. |
| **Database & Persistence** | `backend/app/database/session.py`, `models.py` | 🟢 Operational | Async SQLite storing verified arguments and serialized execution logs. |
| **FastAPI REST API** | `backend/app/api/routes/*.py` | 🟢 Operational | Endpoints: `/api/verify`, `/api/parse-formalize`, `/api/evaluate`, `/api/experiments`, `/api/health`. |
| **Frontend Web App** | `frontend/src/pages/VerifyPage.tsx`, `ExperimentsPage.tsx` | 🟢 Operational | React 18 + Vite + Tailwind CSS + React Flow graph visualizer. |

---

## 3. Current Test Baseline
- Unit Test Suite: `pytest backend/tests/ -v`
- Results: **38 passed in 0.71s**
- Coverage includes: Modus Ponens, Modus Tollens, Hypothetical Syllogism, Disjunctive Syllogism, Affirming the Consequent, Denying the Antecedent, Contradictory Premises, Tautological Conclusions, and Circular Reasoning.

---

## 4. Planned Research Extensions
1. **Counterexample-Guided Formalization Corrector**: Add selective counterexample critique (max 2 rounds) with explicit semantic faithfulness checks.
2. **Multi-Candidate Formalization**: Evaluate up to 3 candidate ASTs for structural consensus and uncertainty quantification.
3. **Formal-First Dataset (200+ examples)**: Programmatic logical structures verified with Z3 first, mapped to natural language second.
4. **Robustness Benchmark**: 6 logical invariance transformations + controlled logical perturbations.
5. **Rigorous Statistics**: Bootstrap 95% CIs, paired McNemar significance tests, ECE/Brier calibration metrics.
6. **Provenance & Paper Readiness**: Versioned prompt repository and structured academic templates.
