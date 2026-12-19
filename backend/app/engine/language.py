from __future__ import annotations


def has_devanagari(text: str) -> bool:
    """Return True if text contains any Devanagari character (U+0900..U+097F)."""
    return any("\u0900" <= ch <= "\u097f" for ch in text)
