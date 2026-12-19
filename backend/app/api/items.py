from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.content.loader import ContentBundle
from backend.app.schemas.common import VisualOut
from backend.app.schemas.items import ItemOptionOut, ItemOut, ItemReasoningOptionOut

router = APIRouter(tags=["items"])


@router.get("/items", response_model=list[ItemOut])
async def list_items(request: Request) -> list[ItemOut]:
    """Return the six diagnostic items without maps_to or correctness."""
    bundle: ContentBundle = request.app.state.content
    result: list[ItemOut] = []
    for item in bundle.items.values():
        item_visual = VisualOut.model_validate(item.visual.model_dump()) if item.visual else None
        options = [
            ItemOptionOut(
                id=opt.id,
                label=opt.label,
                visual=VisualOut.model_validate(opt.visual.model_dump()) if opt.visual else None,
            )
            for opt in item.options
        ]
        reasoning_options = [
            ItemReasoningOptionOut(id=ro.id, label=ro.label) for ro in item.reasoning_options
        ]
        result.append(
            ItemOut(
                id=item.id,
                stem=item.stem,
                visual=item_visual,
                options=options,
                reasoning_options=reasoning_options,
                status=item.status,
            )
        )
    return result
