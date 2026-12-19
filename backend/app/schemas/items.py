from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.common import VisualOut


class ItemReasoningOptionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str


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
    reasoning_options: list[ItemReasoningOptionOut] = Field(default_factory=list)
    status: str


class DemoCaseOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    item_id: str
    option_id: str
    explanation: str | None = None
