from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.content.loader import ContentBundle
from backend.app.engine.exercises import evaluate_exercise_attempt, get_exercise_view
from backend.app.errors import ApiError
from backend.app.ratelimit import DatabaseRateLimiter
from backend.app.schemas.exercises import ExerciseAttemptIn, ExerciseAttemptOut, ExerciseOut

router = APIRouter(tags=["exercises"])


@router.get("/exercises/{exercise_id}", response_model=ExerciseOut)
async def get_exercise(request: Request, exercise_id: str) -> ExerciseOut:
    """Return an exercise without leaking answers, hints, or explanations."""
    bundle: ContentBundle = request.app.state.content
    return get_exercise_view(bundle, exercise_id)


@router.post("/exercises/{exercise_id}/attempts", response_model=ExerciseAttemptOut)
async def post_exercise_attempt(
    request: Request, exercise_id: str, body: ExerciseAttemptIn
) -> ExerciseAttemptOut:
    """Check an exercise attempt without storing state."""
    limiter: DatabaseRateLimiter = request.app.state.exercise_limiter
    client_ip = request.client.host if request.client else "unknown"
    if not limiter.allow(f"ex:ip:{client_ip}"):
        raise ApiError(429, "rate_limited", "Too many exercise attempts. Please wait a moment.")

    bundle: ContentBundle = request.app.state.content
    return evaluate_exercise_attempt(bundle, exercise_id, body)
