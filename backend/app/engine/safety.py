from __future__ import annotations

import re

_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u2060\ufeff]")
_WHITESPACE_RE = re.compile(r"\s+")


def _normalize_for_safety(text: str) -> str:
    """Strip invisible zero-width characters and collapse whitespace before screening."""
    cleaned = _ZERO_WIDTH_RE.sub("", text)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def check_safety(text: str, terms: list[str]) -> bool:
    """Return True if any safety term matches whole-word, case-insensitively."""
    normalized = _normalize_for_safety(text)
    if not normalized:
        return False
    for term in terms:
        cleaned = _normalize_for_safety(term)
        if not cleaned:
            continue
        if re.search(rf"\b{re.escape(cleaned)}\b", normalized, re.IGNORECASE):
            return True
    return False
