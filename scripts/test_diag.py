import asyncio
import sys
from pathlib import Path

backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.services.proof_pipeline import ProofPipeline


async def test():
    pipeline = ProofPipeline()
    arg = "If it rains, the grass is wet. The grass is wet. Therefore, it rains."
    res = await pipeline.verify(arg, include_explanation=True, enable_correction=True)
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    print("STATUS:", res.verification.status)
    print("IS VALID:", res.verification.is_valid)
    print("FORMALIZATION SUCCESS:", res.formalization_success)
    for p in res.premises:
        print(f"  PREMISE: {p.text} -> {p.formal_repr!r} (error: {p.parse_error})")
    print(f"  CONCLUSION: {res.conclusion.text} -> {res.conclusion.formal_repr!r} (error: {res.conclusion.parse_error})")
    if res.correction_trace:
        print("CORRECTION STATUS:", res.correction_trace.status)


if __name__ == "__main__":
    asyncio.run(test())
