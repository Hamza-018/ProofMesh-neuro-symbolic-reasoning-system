# Reproducibility Guide & Execution Artifacts

## 1. Quick Start Reproduction
To reproduce all experimental results, statistical tests, and tables from scratch:

```bash
# 1. Run full automated research suite
python scripts/run_all_experiments.py

# 2. Run standalone smoke verification
python scripts/run_smoke_test.py

# 3. Run unit test suite
pytest backend/tests/ -v
```

---

## 2. Environment & Software Specifications
- **Python**: 3.10+ (tested on Python 3.13.0)
- **Node.js**: v18+ (tested on Node v20.18.0)
- **Theorem Prover**: Z3 Theorem Prover (`z3-solver>=4.12.0`)
- **FastAPI / Uvicorn**: FastAPI 0.115+, Uvicorn 0.32+
- **Frontend Stack**: React 18, TypeScript 5, Vite 5, Tailwind CSS, Lucide Icons, ReactFlow

---

## 3. Configuration & API Keys
All API keys must be provided via the `backend/.env` environment file:
```env
OPENAI_API_KEY=gsk_...
LLM_PROVIDER=groq
LLM_MODEL=llama-3.1-8b-instant
Z3_TIMEOUT_MS=5000
```
> **Security Policy**: API keys are strictly forbidden in client-side code and are masked in all logs.
