from __future__ import annotations

import re

from backend.app.engine.clauses import Clause, split_clauses


def verify_rule_span(redacted: str, start: int, end: int, quote: str) -> bool:
    """Validate deterministic rule span: non-empty exact substring and valid offsets.

    Per Decision 1, does NOT enforce the 3-token minimum so valid 2-token cues are retained.
    """
    if start < 0 or end <= start or end > len(redacted):
        return False
    if not quote:
        return False
    return redacted[start:end] == quote


def ground_verifier_span(redacted: str, evidence: str) -> tuple[int, int, str] | None:
    """Validate and ground an LLM verifier span against redacted text (Section 6.3).

    Enforces >= 3 tokens, <= 200 chars, and exact substring match in redacted text.
    """
    collapsed = " ".join(evidence.strip().split())
    if not collapsed or len(collapsed) > 200:
        return None
    tokens = collapsed.split(" ")
    if len(tokens) < 3:
        return None

    escaped_tokens: list[str] = []
    for token in tokens:
        part = re.escape(token)
        part = re.sub(r"\\?['’‘]", "['’‘]", part)
        part = re.sub(r"\\?[-–—]", "[-–—]", part)
        escaped_tokens.append(part)

    pattern = re.compile(r"\s+".join(escaped_tokens), re.IGNORECASE)
    match = pattern.search(redacted)
    if match is None:
        return None

    start, end = match.start(), match.end()
    matched_text = match.group(0)
    if redacted[start:end] != matched_text:
        return None
    return start, end, matched_text


def clause_list_for_grounding(redacted: str) -> list[Clause]:
    return split_clauses(redacted)
