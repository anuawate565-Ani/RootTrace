from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.content.loader import ContentBundle
from backend.app.schemas.items import DemoCaseOut

router = APIRouter(tags=["demo"])


@router.get("/demo-cases", response_model=list[DemoCaseOut])
async def list_demo_cases(request: Request) -> list[DemoCaseOut]:
    """Return public synthetic demo cases."""
    bundle: ContentBundle = request.app.state.content
    return [
        DemoCaseOut(
            id=dc.id,
            label=dc.label,
            item_id=dc.item_id,
            option_id=dc.option_id,
            explanation=dc.explanation,
        )
        for dc in bundle.demo_cases
        if not dc.test_only
    ]
