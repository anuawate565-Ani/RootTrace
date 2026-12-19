from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.content.loader import ContentBundle
from backend.app.engine.pipeline import run_diagnosis
from backend.app.errors import ApiError
from backend.app.ratelimit import InMemoryRateLimiter
from backend.app.schemas.diagnosis import DiagnosisIn, DiagnosisOut

router = APIRouter(tags=["diagnoses"])


@router.post("/diagnoses", response_model=DiagnosisOut)
async def create_diagnosis(request: Request, body: DiagnosisIn) -> DiagnosisOut:
    """Run stateless misconception diagnosis for a submitted answer and explanation."""
    limiter: InMemoryRateLimiter = request.app.state.diagnosis_limiter
    client_ip = request.client.host if request.client else "unknown"
    if not limiter.allow(client_ip):
        raise ApiError(429, "rate_limited", "Too many diagnosis requests. Please wait a moment.")

    bundle: ContentBundle = request.app.state.content
    return run_diagnosis(bundle, body)
