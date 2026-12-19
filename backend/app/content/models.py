from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DraftStatus = Literal["draft", "reviewed"]
EdgeStatus = Literal["draft", "approved", "rejected"]


class Concept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str


class EdgeReviewer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    role: str


class PrerequisiteEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_concept: str = Field(alias="from")
    to_concept: str = Field(alias="to")
    rationale: str
    status: EdgeStatus
    reviewers: list[EdgeReviewer] = Field(default_factory=list)
    reviewed_on: date | None = None


class ConceptsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concepts: list[Concept]
    edges: list[PrerequisiteEdge]


class CueSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    pattern: str
    scope: list[str] | None = None


class CompiledCue(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    id: str
    misconception_id: str
    pattern_text: str
    regex: re.Pattern[str]


class Misconception(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    statement: str
    observed_concept: str
    suspected_gap: str
    item_id: str
    exercise_id: str
    cues: list[CueSpec]
    student_message: str
    teacher_note: str
    status: DraftStatus
    reviewer: str | None = None
    reviewed_on: date | None = None


class MisconceptionsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    misconceptions: list[Misconception]


class VisualSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["bar"]
    equal_parts: bool
    parts: int
    shaded: int
    widths: list[float] | None = None


class ItemOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    value: str | None = None
    text: str | None = None
    visual: VisualSpec | None = None
    maps_to: str | None = None


class ReasoningOptionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    kind: Literal["correct", "misconception", "alternative", "unsure"]
    maps_to: str | None = None


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    stem: str
    observed_concept: str
    visual: VisualSpec | None = None
    check: str
    options: list[ItemOption]
    reasoning_options: list[ReasoningOptionSpec] = Field(default_factory=list)
    status: DraftStatus
    reviewer: str | None = None
    reviewed_on: date | None = None


class ItemsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[Item]


class ExerciseOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    value: str | None = None
    text: str | None = None
    visual: VisualSpec | None = None


class Exercise(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    misconception_id: str
    title: str
    prompt: str
    visual: VisualSpec | None = None
    options: list[ExerciseOption]
    check: str
    hint: str
    explanation: str
    status: DraftStatus
    reviewer: str | None = None
    reviewed_on: date | None = None


class ExercisesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exercises: list[Exercise]


class DemoCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    item_id: str
    option_id: str
    explanation: str | None = None
    test_only: bool = False


class DemoCasesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    demo_cases: list[DemoCase]


class SafetyTermsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    note: str
    terms: list[str]
