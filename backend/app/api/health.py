from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health")
async def get_health(request: Request) -> dict[str, object]:
    """Return service health, version, and non-secret runtime flags."""
    settings = request.app.state.settings
    return {
        "status": "ok",
        "version": settings.app_version,
        "content_version": settings.content_version,
        "counts": {
            "concepts": 0,
            "misconceptions": 0,
            "items": 0,
            "exercises": 0,
        },
        "edges": {
            "approved": 0,
            "draft": 0,
            "rejected": 0,
        },
        "llm": {
            "enabled": settings.llm_enabled,
            "configured": bool(settings.gemini_api_key and settings.gemini_model),
            "real_student_data_allowed": settings.llm_allow_real_student_data,
        },
        "measurement": {
            "accuracy": "not measured",
        },
    }
