from __future__ import annotations

import re

from backend.app.engine.clauses import Clause

_NEGATION_RE = re.compile(
    r"\b(?:not|no|never|nor|none|nothing|cannot|wrong|incorrect|false|untrue|mistake|myth|[a-z]+n['’‘]t)\b",
    re.IGNORECASE,
)

# Preceding clause explicitly rejects an idea/claim/statement introduced by the next clause.
_PRIOR_META_NEG_RE = re.compile(
    r"(?:\b(?:that|this|the|such|it)(?:['’‘]s)?\s+"
    r"(?:(?:idea|claim|rule|statement|thinking|belief|reasoning|method|shortcut)\s+"
    r"(?:is|was|seems|sounds)\s+)?"
    r"(?:wrong|incorrect|false|untrue|not\s+true|not\s+right|a\s+mistake|a\s+myth)"
    r"|\b(?:it|that|this)(?:['’‘]s|\s+is|\s+was)\s+"
    r"(?:wrong|incorrect|false|untrue|not\s+true|not\s+right|a\s+mistake|a\s+myth)"
    r"(?:\s+to\s+(?:say|think|claim|assume|believe))?"
    r"|\b(?:don['’‘]t|do\s+not|never|cannot|can['’‘]t)\s+"
    r"(?:agree|think|say|believe|claim))\s*$",
    re.IGNORECASE,
)

# Following clause rejects the preceding idea (e.g., "... but that is wrong").
_FOLLOWING_META_NEG_RE = re.compile(
    r"^\s*(?:that|this|it|which)(?:['’‘]s|\s+is|\s+was|\s+isn['’‘]t|\s+is\s+not)?\s*"
    r"(?:wrong|incorrect|false|untrue|not\s+true|not\s+right|a\s+mistake|a\s+myth)\b",
    re.IGNORECASE,
)

_SENTENCE_BREAK_RE = re.compile(r"[.!?]")
_LINKING_PREV_SEP_RE = re.compile(r"(?:because|since|:|,|\bthat\b)", re.IGNORECASE)
_LINKING_NEXT_SEP_RE = re.compile(r"(?:but|yet|which|though|,|;)", re.IGNORECASE)


def is_negated_in_clause(clause: Clause, span_start: int, span_end: int) -> bool:
    """Return True if a negation term appears in clause outside [span_start, span_end)."""
    rel_start = max(0, span_start - clause.start)
    rel_end = min(len(clause.text), span_end - clause.start)
    if rel_start < rel_end:
        masked = clause.text[:rel_start] + (" " * (rel_end - rel_start)) + clause.text[rel_end:]
    else:
        masked = clause.text
    return _NEGATION_RE.search(masked) is not None


def is_span_negated(
    full_text: str,
    clauses: list[Clause],
    clause_idx: int,
    span_start: int,
    span_end: int,
) -> bool:
    """Return True if a cue span is negated in its own clause or via adjacent meta-negation."""
    clause = clauses[clause_idx]
    if is_negated_in_clause(clause, span_start, span_end):
        return True

    # Preceding meta-negation in the same sentence:
    # e.g., "That idea is wrong, because 8 is greater than 4."
    if clause_idx > 0:
        prev_clause = clauses[clause_idx - 1]
        sep = full_text[prev_clause.end : clause.start]
        if (
            not _SENTENCE_BREAK_RE.search(sep)
            and _LINKING_PREV_SEP_RE.search(sep)
            and _PRIOR_META_NEG_RE.search(prev_clause.text)
        ):
            return True

    # Following meta-negation in the same sentence:
    # e.g., "I thought 8 is greater than 4, but that is wrong."
    if clause_idx + 1 < len(clauses):
        next_clause = clauses[clause_idx + 1]
        sep = full_text[clause.end : next_clause.start]
        if (
            not _SENTENCE_BREAK_RE.search(sep)
            and _LINKING_NEXT_SEP_RE.search(sep)
            and _FOLLOWING_META_NEG_RE.search(next_clause.text)
        ):
            return True

    return False
