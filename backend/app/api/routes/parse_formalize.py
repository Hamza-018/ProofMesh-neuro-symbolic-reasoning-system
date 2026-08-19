"""API routes — /api/parse, /api/formalize, /api/health"""
from __future__ import annotations

import logging
import importlib

from fastapi import APIRouter, HTTPException
from app.models.argument import (
    ParseRequest, ParseResponse,
    FormalizeRequest, FormalizeResponse,
    HealthResponse, PremiseResponse, ConclusionResponse,
)
from app.services.parser.argument_parser import ArgumentParser, ArgumentParseError
from app.services.formalizer.logic_formalizer import LogicFormalizer, FormalizationError
from app.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()

_parser = None
_formalizer = None

def get_parser():
    global _parser
    if _parser is None:
        _parser = ArgumentParser()
    return _parser

def get_formalizer():
    global _formalizer
    if _formalizer is None:
        _formalizer = LogicFormalizer()
    return _formalizer


@router.post("/parse", response_model=ParseResponse, summary="Parse argument into premises/conclusion")
async def parse_argument(request: ParseRequest) -> ParseResponse:
    """Use LLM to decompose a natural-language argument into premises and conclusion."""
    try:
        parsed = await get_parser().parse(request.argument)
        return ParseResponse(
            premises=[
                PremiseResponse(text=p.text, index=p.index)
                for p in parsed.premises
            ],
            conclusion=ConclusionResponse(text=parsed.conclusion.text),
            argument_type=parsed.argument_type,
            confidence=parsed.confidence,
            notes=parsed.notes,
        )
    except ArgumentParseError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/formalize", response_model=FormalizeResponse, summary="Formalize statements to logic AST")
async def formalize_argument(request: FormalizeRequest) -> FormalizeResponse:
    """Translate natural-language premises and conclusion into formal logic representations."""
    try:
        result = await get_formalizer().formalize(request.premises, request.conclusion)
        return FormalizeResponse(
            formalized_premises=[
                PremiseResponse(
                    text=fp.natural_language,
                    index=i,
                    formal_repr=fp.formal_str if fp.is_valid() else None,
                    atoms_used=fp.atoms_used,
                    confidence=fp.confidence,
                    parse_error=fp.parse_error,
                )
                for i, fp in enumerate(result.formalized_premises)
            ],
            formalized_conclusion=ConclusionResponse(
                text=result.formalized_conclusion.natural_language,
                formal_repr=result.formalized_conclusion.formal_str if result.formalized_conclusion.is_valid() else None,
                atoms_used=result.formalized_conclusion.atoms_used,
                confidence=result.formalized_conclusion.confidence,
                parse_error=result.formalized_conclusion.parse_error,
            ),
            all_atoms=result.all_atoms,
            success=result.success,
            failed_count=result.failed_count,
        )
    except FormalizationError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check() -> HealthResponse:
    """Check that the service is running and Z3/LLM are configured."""
    z3_ok = False
    try:
        import z3
        s = z3.Solver()
        s.add(z3.Bool("test"))
        s.check()
        z3_ok = True
    except Exception:
        pass

    current_settings = get_settings()
    llm_ok = current_settings.key_is_set

    return HealthResponse(
        status="ok",
        z3_available=z3_ok,
        llm_configured=llm_ok,
    )
