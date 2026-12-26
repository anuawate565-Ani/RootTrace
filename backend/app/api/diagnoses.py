from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request

from backend.app.config import Settings
from backend.app.content.loader import ContentBundle
from backend.app.engine.pipeline import run_diagnosis
from backend.app.errors import ApiError
from backend.app.ratelimit import DatabaseRateLimiter
from backend.app.schemas.diagnosis import DiagnosisIn, DiagnosisOut
from backend.app.verifier.breaker import CircuitBreaker

router = APIRouter(tags=["diagnoses"])

_REPO_ROOT = Path(__file__).resolve().parents[3]


@router.post("/diagnoses", response_model=DiagnosisOut)
async def create_diagnosis(request: Request, body: DiagnosisIn) -> DiagnosisOut:
    """Run stateless misconception diagnosis for a submitted answer and explanation."""
    limiter: DatabaseRateLimiter = request.app.state.diagnosis_limiter
    client_ip = request.client.host if request.client else "unknown"
    if not limiter.allow(f"diag:ip:{client_ip}"):
        raise ApiError(429, "rate_limited", "Too many diagnosis requests. Please wait a moment.")

    bundle: ContentBundle = request.app.state.content
    settings: Settings = request.app.state.settings
    breaker: CircuitBreaker = request.app.state.verifier_breaker
    return run_diagnosis(
        bundle=bundle,
        body=body,
        settings=settings,
        breaker=breaker,
        privacy_doc_path=_REPO_ROOT / "docs" / "PRIVACY.md",
    )
