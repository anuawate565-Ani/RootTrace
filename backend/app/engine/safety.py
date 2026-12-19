from __future__ import annotations

import re


def check_safety(text: str, terms: list[str]) -> bool:
    """Return True if any safety term matches whole-word, case-insensitively."""
    for term in terms:
        cleaned = term.strip()
        if not cleaned:
            continue
        if re.search(rf"\b{re.escape(cleaned)}\b", text, re.IGNORECASE):
            return True
    return False
