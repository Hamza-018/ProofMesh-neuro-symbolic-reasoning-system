"""
main.py — FastAPI application entry point.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database.session import create_tables
from app.api.routes.verify import router as verify_router
from app.api.routes.parse_formalize import router as parse_router
from app.api.routes.evaluate import router as eval_router

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: initialise DB and report API key status safely."""
    logger.info("ProofMesh backend starting up…")

    # ── API key check ──────────────────────────────────────────────────────
    # Log EXACTLY one of two messages. Never log the key value or any fragment.
    if settings.key_is_set:
        logger.info("OPENAI_API_KEY is configured  [model: %s, env: %s]",
                    settings.llm_model, settings.env_file_path)
    else:
        logger.warning(
            "OPENAI_API_KEY is missing — LLM calls will fail at runtime. "
            "Edit %s and set  OPENAI_API_KEY=sk-...  then restart.",
            settings.env_file_path,
        )

    await create_tables()
    logger.info("Database tables ready.")
    yield
    logger.info("ProofMesh backend shutting down.")


app = FastAPI(
    title="ProofMesh API",
    description=(
        "Neuro-Symbolic LLM Reasoning Verification System. "
        "Combines LLM-based natural-language understanding with Z3 symbolic verification."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(verify_router,  prefix="/api", tags=["Verification"])
app.include_router(parse_router,   prefix="/api", tags=["Parse & Formalize"])
app.include_router(eval_router,    prefix="/api", tags=["Evaluation"])


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": "ProofMesh",
        "version": "1.0.0",
        "description": "Neuro-Symbolic LLM Reasoning Verification",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Root"])
async def health():
    """
    Configuration health check.
    Returns llm_configured=true/false — NEVER the key value.
    """
    current_settings = get_settings()
    return {
        "status": "ok",
        "llm_provider": current_settings.llm_provider,
        "llm_model": current_settings.llm_model,
        "llm_configured": current_settings.key_is_set,
        "llm_status": (
            "OPENAI_API_KEY is configured"
            if current_settings.key_is_set
            else "OPENAI_API_KEY is missing"
        ),
        "env_file": current_settings.env_file_path,
    }
