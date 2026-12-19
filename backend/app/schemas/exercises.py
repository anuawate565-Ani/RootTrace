from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.common import VisualOut


class ExerciseOptionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    visual: VisualOut | None = None


class ExerciseOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    prompt: str
    visual: VisualOut | None = None
    options: list[ExerciseOptionOut]
    content_version: str
    status: str


class ExerciseAttemptIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_id: str
    attempt: Literal[1, 2]


class ExerciseAttemptOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correct: bool
    hint: str | None = None
    explanation: str | None = None
    correct_option_id: str | None = None
