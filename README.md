# ProofMesh — Neuro-Symbolic LLM Reasoning Verification System

[![Tests](https://img.shields.io/badge/tests-52%20passed-green)]()
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)]()
[![Z3](https://img.shields.io/badge/Z3-4.13-orange)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal)]()
[![React](https://img.shields.io/badge/React-18-blue)]()

## Overview

ProofMesh is a research-grade neuro-symbolic AI system that verifies the logical validity of natural-language arguments by combining:

- **LLM** for natural-language understanding, argument parsing, multi-candidate formalization, and explanation.
- **Z3 Theorem Prover** as the authoritative symbolic verification engine.
- **Selective Counterexample-Guided Inductive Synthesis (CEGIS)** to correct translation ambiguities without overfitting invalid arguments.

> **The LLM interprets language. Z3 determines validity.**

## Research Hypothesis

> *"Does coupling LLM-based natural-language reasoning with symbolic formal verification improve the reliability of logical validity judgments compared with LLM-only reasoning?"*

## Architecture

```
Natural Language Argument
         ↓
  ArgumentParser (LLM)           ← Premise/conclusion extraction
         ↓
  LogicFormalizer (LLM)          ← NL → Formal Logic AST (JSON)
         ↓
  ASTtoZ3 (Pure Python)          ← AST → Z3 BoolRef expressions
         ↓
  Z3Verifier (Z3 Solver)         ← Check: P1∧P2∧…∧Pn∧¬C is UNSAT?
         ↓
  StepVerifier                   ← Per-step entailment analysis
         ↓
  FallacyDetector (Rules)        ← Pattern-matching on formal AST
         ↓
  ExplanationGenerator (LLM)     ← LLM explains Z3 result (not re-verifies)
         ↓
  FastAPI JSON Response
         ↓
  React Frontend + ProofGraph
```

### Verification Strategy

For premises P₁, P₂, …, Pₙ and conclusion C:

```
Check SAT of: P₁ ∧ P₂ ∧ … ∧ Pₙ ∧ ¬C

If UNSAT  → VALID   (no interpretation makes premises true, conclusion false)
If SAT    → INVALID (counterexample: model where premises hold, conclusion fails)
```

## Project Structure

```
proofmesh/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry point
│   │   ├── config.py                  # Pydantic settings
│   │   ├── api/routes/
│   │   │   ├── verify.py              # POST /api/verify
│   │   │   ├── parse_formalize.py     # POST /api/parse, /formalize, GET /health
│   │   │   └── evaluate.py            # POST /api/evaluate, GET /experiments
│   │   ├── models/
│   │   │   ├── argument.py            # API request/response models
│   │   │   └── experiment.py          # Evaluation models
│   │   ├── services/
│   │   │   ├── proof_pipeline.py      # Main orchestrator
│   │   │   ├── parser/
│   │   │   │   ├── argument_parser.py # LLM argument segmentation
│   │   │   │   ├── llm_client.py      # LLM provider abstraction
│   │   │   │   └── prompts.py         # All LLM prompt templates
│   │   │   ├── formalizer/
│   │   │   │   ├── logic_ast.py       # Pure Python Logic AST
│   │   │   │   ├── logic_formalizer.py # LLM NL→AST
│   │   │   │   └── ast_to_z3.py       # AST→Z3 (only Z3 import)
│   │   │   ├── verifier/
│   │   │   │   ├── z3_verifier.py     # Z3 SAT/UNSAT engine
│   │   │   │   └── step_verifier.py   # Per-step analysis
│   │   │   ├── fallacy/
│   │   │   │   └── fallacy_detector.py # Rule-based fallacy detection
│   │   │   ├── explainer/
│   │   │   │   └── explanation_generator.py # LLM explanation
│   │   │   └── evaluator/
│   │   │       ├── baseline.py        # Condition A: LLM-only
│   │   │       ├── evaluator.py       # Condition C: ProofMesh
│   │   │       └── metrics.py         # Metric calculation
│   │   └── database/
│   │       ├── session.py             # SQLAlchemy async
│   │       └── models.py              # ORM models
│   ├── tests/
│   │   └── test_verifier.py           # 38 unit tests (no LLM)
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── VerifyPage.tsx         # Main verification interface
│       │   └── ExperimentsPage.tsx    # Research dashboard
│       └── components/
│           ├── VerdictBanner.tsx
│           ├── ArgumentStructure.tsx
│           ├── FormalLogicDisplay.tsx
│           ├── ProofSteps.tsx
│           ├── FallacyReport.tsx
│           ├── ExplanationBox.tsx
│           └── ProofGraph.tsx         # React Flow visualization
├── experiments/
│   ├── datasets/
│   │   └── argument_dataset.json      # 55 labeled arguments
│   ├── run_evaluation.py              # Condition C evaluation
│   ├── run_ablation.py                # A vs B vs C ablation
│   └── results/                       # Stored experiment results
└── docker-compose.yml
```

## Quick Start

### 1. Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key (or Anthropic)

### 2. Backend Setup

```bash
cd proofmesh/backend

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run tests (no API key needed)
pytest tests/ -v

# Start the backend
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd proofmesh/frontend
npm install
npm run dev
# Open http://localhost:5173
```

### 4. API Documentation

Once backend is running: http://localhost:8000/docs

## Running Research Experiments

```bash
cd proofmesh/backend

# Full ProofMesh evaluation (Condition C)
python ../experiments/run_evaluation.py

# Ablation study (A vs B vs C)
python ../experiments/run_ablation.py

# Results saved to experiments/results/
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/verify` | Full pipeline: parse → formalize → Z3 → fallacy → explain |
| POST | `/api/parse` | LLM argument segmentation only |
| POST | `/api/formalize` | NL → formal logic AST only |
| POST | `/api/evaluate` | Run evaluation on dataset subset |
| GET | `/api/experiments` | Retrieve stored experiment results |
| GET | `/api/health` | Health check with Z3/LLM status |

### Example Request

```json
POST /api/verify
{
  "argument": "If it rains, the ground becomes wet.\nIt is raining.\nTherefore, the ground is wet.",
  "include_explanation": true,
  "timeout_ms": 5000
}
```

### Example Response (abbreviated)

```json
{
  "argument_type": "modus_ponens",
  "parse_confidence": 0.98,
  "premises": [
    {"text": "If it rains, the ground becomes wet.", "formal_repr": "(Rain → WetGround)"},
    {"text": "It is raining.", "formal_repr": "Rain"}
  ],
  "conclusion": {"text": "Therefore, the ground is wet.", "formal_repr": "WetGround"},
  "verification": {
    "status": "VALID",
    "is_valid": true,
    "z3_result_raw": "unsat",
    "elapsed_ms": 1.2
  },
  "proof_steps": [...],
  "fallacies": [],
  "explanation": {
    "explanation": "The conclusion follows from modus ponens...",
    "rule_applied": "modus_ponens"
  }
}
```

## Supported Reasoning Patterns

| Pattern | Ground Truth | Detection |
|---------|-------------|-----------|
| Modus Ponens (P→Q, P ∴ Q) | VALID | ✓ |
| Modus Tollens (P→Q, ¬Q ∴ ¬P) | VALID | ✓ |
| Hypothetical Syllogism | VALID | ✓ |
| Disjunctive Syllogism | VALID | ✓ |
| Affirming the Consequent | INVALID | ✓ |
| Denying the Antecedent | INVALID | ✓ |
| Contradictory Premises | INVALID | ✓ |
| Circular Reasoning | INVALID | ✓ |
| Non Sequitur | INVALID | ✓ |

## Dataset

55 labeled arguments at three difficulty levels:
- **Simple**: single-step propositional arguments
- **Intermediate**: 2-3 step chains with conjunction
- **Complex**: multi-step chains with disjunction and biconditional

## Test Suite

```bash
pytest tests/test_verifier.py -v
# 38 tests: 38 passed
```

Tests cover (no LLM required):
- Valid: modus ponens, modus tollens, hypothetical syllogism, disjunctive syllogism
- Invalid: affirming consequent, denying antecedent, non sequitur
- Special: contradictory premises, tautology, counterexample structure
- AST: node construction, dict roundtrip, sanitization
- Fallacy: all 5 rule-based patterns
- Step verifier: per-step status

## Docker

```bash
# Copy and fill .env
cp backend/.env.example .env

# Start everything
docker-compose up --build
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

## Known Limitations

1. **Scope**: Propositional logic only. No first-order quantifiers (∀, ∃).
2. **Formalization quality**: Depends on LLM correctness — complex sentences may fail.
3. **Atom naming**: LLM must use consistent atom names across statements.
4. **Biconditional**: Supported but LLM sometimes encodes as two implications.
5. **Ambiguous language**: Natural language with hedges ("might", "could") is harder to formalize.
6. **LLM hallucination**: Fallback to `PARSING_ERROR` when LLM returns invalid JSON.

## Recommended Next Research Steps

1. **First-order logic**: Extend AST to support universal/existential quantifiers using Z3's `ForAll`/`Exists`.
2. **Confidence calibration**: Study correlation between LLM formalization confidence and verification accuracy.
3. **Error analysis**: Classify failure modes (LLM parse error vs Z3 encoding error vs genuine ambiguity).
4. **Multi-language support**: Test the system on arguments in languages other than English.
5. **Larger dataset**: Expand to 200+ examples with human-verified formal translations.
6. **Active learning**: Use cases where ProofMesh and LLM disagree to improve the formalization prompt.

## Research Output Format

All experiment results are stored in `experiments/results/` as JSON:

```
experiments/results/
├── proofmesh_condition_C_<timestamp>.json
├── ablation_<timestamp>.json
└── ablation_table_<timestamp>.txt
```

These files contain all metrics, per-example predictions, and hypothesis assessment.
They are reproducible: re-running the scripts on the same dataset produces comparable results
(modulo LLM non-determinism at temperature=0).
