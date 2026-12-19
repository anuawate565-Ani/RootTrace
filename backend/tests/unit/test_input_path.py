from __future__ import annotations

import pytest

from backend.app.engine.clauses import find_clause_for_offset, split_clauses
from backend.app.engine.language import has_devanagari
from backend.app.engine.negation import is_negated_in_clause
from backend.app.engine.redaction import redact
from backend.app.engine.safety import check_safety


@pytest.mark.parametrize(
    ("raw", "expected_cat"),
    [
        ("Email me at rahul.k@school.edu.in please", "email"),
        ("Check https://example.com/profile and www.example.org.", "url"),
        ("Call +91 9876543210 or 09876543210 or 9876543210", "mobile"),
        ("My id is 1234 5678 9012 or 1234-5678-9012", "identifier_12"),
        ("PAN is ABCDE1234F here", "pan"),
    ],
)
def test_redaction_positive_categories(raw: str, expected_cat: str) -> None:
    redacted_text, categories = redact(raw)
    assert "[removed]" in redacted_text
    assert expected_cat in categories


@pytest.mark.parametrize(
    "math_expr",
    [
        "1/8",
        "12/16",
        "0.375",
        "3 × 1000000 = 3000000",
        "15/08/2026",
        "2 1/4",
        "10/20 = 1/2",
    ],
)
def test_redaction_preserves_math_expressions(math_expr: str) -> None:
    redacted_text, categories = redact(math_expr)
    assert redacted_text == math_expr
    assert categories == []


def test_safety_stop_whole_word_case_insensitive() -> None:
    terms = ["fixture_unsafe_term"]
    assert check_safety("This has FIXTURE_UNSAFE_TERM inside", terms) is True
    assert check_safety("This has prefixfixture_unsafe_termsuffix", terms) is False


def test_devanagari_detection() -> None:
    assert has_devanagari("आठ बड़ा है") is True
    assert has_devanagari("8 is greater than 4") is False


def test_clause_offsets_and_masked_negation() -> None:
    text = (
        "1/8 is greater because 8 is greater than 4, "
        "and it is not true that pieces don't need to be the same."
    )
    clauses = split_clauses(text)
    for c in clauses:
        assert text[c.start : c.end] == c.text

    # Unnegated cue in second clause
    pos = text.index("8 is greater than 4")
    c2 = find_clause_for_offset(clauses, pos)
    assert c2 is not None
    assert is_negated_in_clause(c2, pos, pos + len("8 is greater than 4")) is False

    # Masked cue containing "don't" with external "not" in same clause
    cue = "don't need to be the same"
    cue_pos = text.index(cue)
    c3 = find_clause_for_offset(clauses, cue_pos)
    assert c3 is not None
    assert is_negated_in_clause(c3, cue_pos, cue_pos + len(cue)) is True

    # Without external "not", "pieces don't need to be the same" is NOT negated
    plain = "pieces don't need to be the same"
    plain_clauses = split_clauses(plain)
    p_pos = plain.index("don't need to be the same")
    assert (
        is_negated_in_clause(plain_clauses[0], p_pos, p_pos + len("don't need to be the same"))
        is False
    )
