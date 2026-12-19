from __future__ import annotations

import re

from backend.app.engine.clauses import Clause

_NEGATION_RE = re.compile(
    r"\b(?:not|no|never|nor|none|nothing|cannot|wrong|incorrect|false|untrue|mistake|myth|[a-z]+n['’‘]t)\b",
    re.IGNORECASE,
)


def is_negated_in_clause(clause: Clause, span_start: int, span_end: int) -> bool:
    """Return True if a negation term appears in clause outside [span_start, span_end)."""
    rel_start = max(0, span_start - clause.start)
    rel_end = min(len(clause.text), span_end - clause.start)
    if rel_start < rel_end:
        masked = clause.text[:rel_start] + (" " * (rel_end - rel_start)) + clause.text[rel_end:]
    else:
        masked = clause.text
    return _NEGATION_RE.search(masked) is not None
