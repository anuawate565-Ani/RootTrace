from __future__ import annotations

import re

_ADJ_EXCLUDE_LEFT = r"(?<![\d/.+\-×÷])"
_ADJ_EXCLUDE_RIGHT = r"(?![\d/.+\-×÷])"

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "url",
        re.compile(r"\b(?:https?://[^\s<>()]+|www\.[^\s<>()]+)", re.IGNORECASE),
    ),
    (
        "identifier_12",
        re.compile(rf"{_ADJ_EXCLUDE_LEFT}\d{{4}}[ -]\d{{4}}[ -]\d{{4}}{_ADJ_EXCLUDE_RIGHT}"),
    ),
    (
        "mobile",
        re.compile(rf"{_ADJ_EXCLUDE_LEFT}(?:(?:\+91|0)[\s\-]?)?[6-9]\d{{9}}{_ADJ_EXCLUDE_RIGHT}"),
    ),
    (
        "pan",
        re.compile(r"(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9])"),
    ),
]


def redact(text: str) -> tuple[str, list[str]]:
    """Redact PII tokens with '[removed]' while preserving math expressions.

    Returns (redacted_text, sorted_unique_categories).
    """
    current = text
    found_categories: set[str] = set()

    for category, pattern in _PATTERNS:

        def _replace(match: re.Match[str], cat: str = category) -> str:
            token = match.group(0)
            if cat == "url":
                stripped = token.rstrip(".,;:!?")
                trailing = token[len(stripped) :]
                found_categories.add(cat)
                return "[removed]" + trailing
            found_categories.add(cat)
            return "[removed]"

        current = pattern.sub(_replace, current)

    return current, sorted(found_categories)
