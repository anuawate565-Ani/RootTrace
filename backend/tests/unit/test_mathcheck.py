from __future__ import annotations

from dataclasses import dataclass

import pytest

from backend.app.engine.mathcheck import (
    parse_fraction,
    resolve_correct_option_id,
    validate_visual,
)


@dataclass
class DummyVisual:
    kind: str = "bar"
    equal_parts: bool = True
    parts: int = 3
    shaded: int = 1
    widths: list[float] | None = None


@dataclass
class DummyOption:
    id: str
    label: str
    value: str | None = None
    text: str | None = None
    visual: DummyVisual | None = None


def test_parse_fraction_exact_and_equivalents() -> None:
    assert parse_fraction("2/4") == parse_fraction("1/2")
    assert parse_fraction("4/6") == parse_fraction("2/3")


@pytest.mark.parametrize(
    "bad",
    ["1/0", "0/0", "-1/2", "+1/2", "1.5/2", "2 1/4", "abc", "3"],
)
def test_parse_fraction_rejects_invalid_inputs(bad: str) -> None:
    with pytest.raises(ValueError):
        parse_fraction(bad)


def test_max_check_tie_fails() -> None:
    options = [
        DummyOption(id="A", label="1/2", value="1/2"),
        DummyOption(id="B", label="2/4", value="2/4"),
    ]
    with pytest.raises(ValueError, match="Tie"):
        resolve_correct_option_id("max", options)


def test_text_check_normalizes_case_and_whitespace() -> None:
    options = [
        DummyOption(id="A", label="Three Fifths", text="  Three   Fifths "),
        DummyOption(id="B", label="five thirds", text="five thirds"),
    ]
    assert resolve_correct_option_id("text three fifths", options) == "A"


def test_visual_validation_edge_cases() -> None:
    validate_visual(DummyVisual(parts=2, shaded=0))
    validate_visual(DummyVisual(parts=12, shaded=12))
    validate_visual(DummyVisual(equal_parts=False, parts=3, shaded=1, widths=[0.2, 0.3, 0.5]))

    with pytest.raises(ValueError, match="between 2 and 12"):
        validate_visual(DummyVisual(parts=1, shaded=1))
    with pytest.raises(ValueError, match="between 2 and 12"):
        validate_visual(DummyVisual(parts=13, shaded=1))
    with pytest.raises(ValueError, match="shaded"):
        validate_visual(DummyVisual(parts=4, shaded=5))
    with pytest.raises(ValueError, match="sum to 1.0"):
        validate_visual(DummyVisual(parts=3, shaded=1, widths=[0.2, 0.2, 0.2]))
