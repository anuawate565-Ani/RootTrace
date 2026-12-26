from __future__ import annotations

import re
from dataclasses import dataclass

_BOUNDARY_RE = re.compile(
    r"[.!?;:,]|\b(?:but|so|because|however|although|while|whereas)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Clause:
    start: int
    end: int
    text: str


def split_clauses(text: str) -> list[Clause]:
    """Split text into clauses preserving exact character offsets into text."""
    clauses: list[Clause] = []
    cursor = 0
    for match in _BOUNDARY_RE.finditer(text):
        seg_start = cursor
        seg_end = match.start()
        if seg_end > seg_start and text[seg_start:seg_end].strip():
            clauses.append(Clause(start=seg_start, end=seg_end, text=text[seg_start:seg_end]))
        cursor = match.end()
    if cursor < len(text) and text[cursor:].strip():
        clauses.append(Clause(start=cursor, end=len(text), text=text[cursor:]))
    return clauses


def find_clause_for_offset(clauses: list[Clause], offset: int) -> Clause | None:
    """Return the clause containing the given character offset."""
    for clause in clauses:
        if clause.start <= offset < clause.end:
            return clause
    return None
