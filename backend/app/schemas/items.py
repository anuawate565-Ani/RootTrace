from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.common import VisualOut


class ItemOptionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    visual: VisualOut | None = None


class ItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    stem: str
    visual: VisualOut | None = None
    options: list[ItemOptionOut]
    status: str


class DemoCaseOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    item_id: str
    option_id: str
    explanation: str | None = None
