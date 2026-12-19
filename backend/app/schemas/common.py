from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class VisualOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    equal_parts: bool
    parts: int
    shaded: int
    widths: list[float] | None = None
