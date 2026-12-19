from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.content.loader import ContentBundle

router = APIRouter(tags=["health"])


@router.get("/health")
async def get_health(request: Request) -> dict[str, object]:
    """Return service health, version, content counts, and non-secret runtime flags."""
    settings = request.app.state.settings
    bundle: ContentBundle = request.app.state.content

    approved_edges = sum(1 for e in bundle.edges if e.status == "approved")
    draft_edges = sum(1 for e in bundle.edges if e.status == "draft")
    rejected_edges = sum(1 for e in bundle.edges if e.status == "rejected")

    return {
        "status": "ok",
        "version": settings.app_version,
        "content_version": bundle.content_version,
        "counts": {
            "concepts": len(bundle.concepts),
            "misconceptions": len(bundle.misconceptions),
            "items": len(bundle.items),
            "exercises": len(bundle.exercises),
        },
        "edges": {
            "approved": approved_edges,
            "draft": draft_edges,
            "rejected": rejected_edges,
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
