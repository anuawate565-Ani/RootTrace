from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class DiagnosisIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str
    option_id: str
    explanation: str | None = None
    reasoning_option_id: str | None = None


class CorrectnessOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_correct: bool
    correct_option_id: str


class HighlightOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: int
    end: int
    misconception_id: str
    source: Literal["rule", "verifier"]


class ExplanationOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["not_provided", "analysed", "not_analysed_language", "safety_stop"]
    text: str | None = None
    redactions: list[str]
    highlights: list[HighlightOut]


class SpanOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: int
    end: int


class ConceptRefOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: str
    name: str


class TraceOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["reviewed_path", "no_reviewed_path", "not_needed"]
    message: str
    steps: list[ConceptRefOut]


class FindingOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    misconception_id: str
    name: str
    student_message: str
    strength: Literal["choice_and_explanation", "explanation_only"]
    strength_label: str
    quote: str
    span: SpanOut
    idea_to_practise: ConceptRefOut
    trace: TraceOut
    exercise_id: str


class PatternCheckOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    misconception_id: str
    name: str
    message: str


class NotConfirmedOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    misconception_id: str
    reason: Literal["negated", "not_found_by_verifier", "ungrounded"]


class DiagnosisOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_version: str
    correctness: CorrectnessOut | None
    explanation: ExplanationOut
    findings: list[FindingOut]
    pattern_checks: list[PatternCheckOut]
    not_confirmed: list[NotConfirmedOut]
    notices: list[str]
    safety_message: str | None
    mode: Literal["rules_only", "rules_plus_verifier"]
