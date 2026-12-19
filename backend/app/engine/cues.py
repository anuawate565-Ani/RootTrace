from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.content.models import CompiledCue
from backend.app.engine.clauses import Clause, find_clause_for_offset
from backend.app.engine.grounding import verify_rule_span
from backend.app.engine.negation import is_negated_in_clause


@dataclass(frozen=True)
class AcceptedSpan:
    start: int
    end: int
    misconception_id: str
    quote: str
    source: Literal["rule", "verifier"]
    cue_id: str | None = None


@dataclass(frozen=True)
class CueScanResult:
    accepted: list[AcceptedSpan]
    negated_misconceptions: set[str]


def scan_rule_cues(
    redacted: str,
    clauses: list[Clause],
    candidates: set[str],
    cues: list[CompiledCue],
) -> CueScanResult:
    """Match candidate misconception cues and filter out clause-negated matches."""
    accepted: list[AcceptedSpan] = []
    negated: set[str] = set()

    for cue in cues:
        if cue.misconception_id not in candidates:
            continue
        for match in cue.regex.finditer(redacted):
            start, end = match.start(), match.end()
            quote = match.group(0)
            if not verify_rule_span(redacted, start, end, quote):
                continue
            clause = find_clause_for_offset(clauses, start)
            if clause is not None and is_negated_in_clause(clause, start, end):
                negated.add(cue.misconception_id)
                continue
            accepted.append(
                AcceptedSpan(
                    start=start,
                    end=end,
                    misconception_id=cue.misconception_id,
                    quote=quote,
                    source="rule",
                    cue_id=cue.id,
                )
            )

    return CueScanResult(accepted=accepted, negated_misconceptions=negated)
