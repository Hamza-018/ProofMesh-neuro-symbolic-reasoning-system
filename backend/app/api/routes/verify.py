"""API routes — /api/verify"""
from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.argument import VerifyRequest, VerifyResponse
from app.services.proof_pipeline import ProofPipeline
from app.database.session import get_db
from app.database.models import ArgumentLog

router = APIRouter()
logger = logging.getLogger(__name__)
_pipeline: ProofPipeline | None = None

def get_pipeline() -> ProofPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = ProofPipeline()
    return _pipeline


@router.post("/verify", response_model=VerifyResponse, summary="Verify a logical argument")
async def verify_argument(
    request: VerifyRequest,
    db: AsyncSession = Depends(get_db),
) -> VerifyResponse:
    """
    Run the full neuro-symbolic verification pipeline on a natural-language argument.

    Pipeline: NL → LLM Parse → Formalize → Z3 Verify → Step Analysis → Fallacy → Explain
    """
    if not request.argument.strip():
        raise HTTPException(status_code=422, detail="Argument text cannot be empty.")

    try:
        result = await get_pipeline().verify(
            argument=request.argument,
            include_explanation=request.include_explanation,
            timeout_ms=request.timeout_ms,
            enable_correction=request.enable_correction,
            enable_candidates=request.enable_candidates,
        )

        # Persist to database
        log = ArgumentLog(
            argument_text=request.argument,
            argument_type=result.argument_type,
            verification_status=result.verification.status.value,
            is_valid=result.verification.is_valid,
            formalization_success=result.formalization_success,
            parse_confidence=result.parse_confidence,
            elapsed_ms=result.verification.elapsed_ms,
        )
        log.set_result(result.model_dump())
        db.add(log)
        await db.commit()

        return result

    except Exception as e:
        logger.error(f"Verification failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Verification error: {str(e)}")
