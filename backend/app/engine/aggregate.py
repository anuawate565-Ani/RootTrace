from __future__ import annotations

from collections import defaultdict
from typing import Literal

from backend.app.content.loader import ContentBundle
from backend.app.engine.cues import AcceptedSpan
from backend.app.engine.trace import compute_trace
from backend.app.schemas.diagnosis import (
    ConceptRefOut,
    FindingOut,
    HighlightOut,
    NotConfirmedOut,
    PatternCheckOut,
    SpanOut,
)

PATTERN_CHECK_MESSAGE = "Your answer matches a common idea. Explain your thinking to check it."
REASONING_PATTERN_CHECK_MESSAGE = (
    "Your reasoning choice matches a common idea. Write your own explanation to check it."
)


def aggregate_evidence(
    bundle: ContentBundle,
    candidates: list[str],
    selected_maps_to: str | None,
    accepted_spans: list[AcceptedSpan],
    negated_ids: set[str],
    verifier_ungrounded: set[str],
    verifier_not_found: set[str],
    selected_reasoning_maps_to: str | None = None,
) -> tuple[list[FindingOut], list[PatternCheckOut], list[NotConfirmedOut], list[HighlightOut]]:
    """Aggregate rule/verifier spans and choice evidence into findings and pattern checks."""
    spans_by_m: dict[str, list[AcceptedSpan]] = defaultdict(list)
    for sp in accepted_spans:
        spans_by_m[sp.misconception_id].append(sp)

    findings: list[FindingOut] = []
    pattern_checks: list[PatternCheckOut] = []
    not_confirmed: list[NotConfirmedOut] = []
    highlights: list[HighlightOut] = []

    for mid in sorted(candidates):
        m = bundle.misconceptions[mid]
        m_spans = sorted(spans_by_m.get(mid, []), key=lambda s: (s.start, -(s.end - s.start)))
        has_text = len(m_spans) > 0
        has_choice = selected_maps_to == mid
        has_reasoning_choice = selected_reasoning_maps_to == mid

        if has_text:
            earliest = m_spans[0]
            strength: Literal["choice_and_explanation", "explanation_only"] = (
                "choice_and_explanation" if has_choice else "explanation_only"
            )
            strength_label = (
                "Seen in your answer and your explanation"
                if has_choice
                else "Seen in your explanation"
            )
            gap_concept = bundle.concepts[m.suspected_gap]
            trace = compute_trace(bundle, m.suspected_gap, m.observed_concept)
            findings.append(
                FindingOut(
                    misconception_id=mid,
                    name=m.name,
                    student_message=m.student_message,
                    strength=strength,
                    strength_label=strength_label,
                    quote=earliest.quote,
                    span=SpanOut(start=earliest.start, end=earliest.end),
                    idea_to_practise=ConceptRefOut(
                        concept_id=gap_concept.id, name=gap_concept.name
                    ),
                    trace=trace,
                    exercise_id=m.exercise_id,
                )
            )
            for sp in m_spans:
                highlights.append(
                    HighlightOut(
                        start=sp.start,
                        end=sp.end,
                        misconception_id=mid,
                        source=sp.source,
                    )
                )
        else:
            if has_choice:
                pattern_checks.append(
                    PatternCheckOut(
                        misconception_id=mid,
                        name=m.name,
                        message=PATTERN_CHECK_MESSAGE,
                    )
                )
            elif has_reasoning_choice and not accepted_spans and mid not in negated_ids:
                pattern_checks.append(
                    PatternCheckOut(
                        misconception_id=mid,
                        name=m.name,
                        message=REASONING_PATTERN_CHECK_MESSAGE,
                    )
                )
            if mid in negated_ids:
                not_confirmed.append(NotConfirmedOut(misconception_id=mid, reason="negated"))
            elif mid in verifier_ungrounded:
                not_confirmed.append(NotConfirmedOut(misconception_id=mid, reason="ungrounded"))
            elif mid in verifier_not_found:
                not_confirmed.append(
                    NotConfirmedOut(misconception_id=mid, reason="not_found_by_verifier")
                )

    highlights.sort(key=lambda h: (h.start, h.end, h.misconception_id))
    return findings, pattern_checks, not_confirmed, highlights
