from __future__ import annotations

import re
from collections.abc import Sequence
from fractions import Fraction
from typing import Protocol

_FRACTION_RE = re.compile(r"^(\d+)/(\d+)$")


class VisualLike(Protocol):
    @property
    def kind(self) -> str: ...
    @property
    def equal_parts(self) -> bool: ...
    @property
    def parts(self) -> int: ...
    @property
    def shaded(self) -> int: ...
    @property
    def widths(self) -> list[float] | None: ...


class OptionLike(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def label(self) -> str: ...
    @property
    def value(self) -> str | None: ...
    @property
    def text(self) -> str | None: ...
    @property
    def visual(self) -> VisualLike | None: ...


def parse_fraction(raw: str) -> Fraction:
    """Parse a positive-syntax fraction 'a/b' into an exact Fraction.

    Rejects zero denominators, non-integers, mixed numbers, and signs.
    """
    match = _FRACTION_RE.fullmatch(raw.strip())
    if not match:
        raise ValueError(f"Invalid fraction format (expected 'a/b' unsigned integers): {raw!r}")
    num = int(match.group(1))
    den = int(match.group(2))
    if den == 0:
        raise ValueError(f"Zero denominator is not allowed: {raw!r}")
    return Fraction(num, den)


def validate_visual(visual: VisualLike) -> None:
    """Validate a bar visual (2-12 parts, shaded <= parts, widths sum to 1)."""
    if visual.kind != "bar":
        raise ValueError(f"Unsupported visual kind: {visual.kind!r}")
    if not (2 <= visual.parts <= 12):
        raise ValueError(f"Visual parts must be between 2 and 12, got {visual.parts}")
    if not (0 <= visual.shaded <= visual.parts):
        raise ValueError(f"Visual shaded ({visual.shaded}) must be between 0 and {visual.parts}")
    if visual.widths is not None:
        if len(visual.widths) != visual.parts:
            raise ValueError("Visual widths length must match parts")
        if any(w <= 0 for w in visual.widths):
            raise ValueError("Visual widths must be positive")
        total = sum(visual.widths)
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Visual widths must sum to 1.0, got {total}")


def evaluate_options(check: str, options: Sequence[OptionLike]) -> list[str]:
    """Return IDs of options that pass the deterministic check."""
    parts = check.strip().split(maxsplit=1)
    kind = parts[0]

    if kind == "max":
        if len(parts) != 1:
            raise ValueError(f"'max' check takes no argument: {check!r}")
        values: list[tuple[str, Fraction]] = []
        for opt in options:
            if opt.value is None:
                raise ValueError(f"Option {opt.id} missing 'value' for 'max' check")
            values.append((opt.id, parse_fraction(opt.value)))
        max_val = max(val for _, val in values)
        winners = [opt_id for opt_id, val in values if val == max_val]
        if len(winners) > 1:
            raise ValueError(f"Tie detected for 'max' check: {winners}")
        return winners

    if kind == "equals":
        if len(parts) != 2:
            raise ValueError(f"'equals' check requires a target fraction: {check!r}")
        target = parse_fraction(parts[1])
        winners = []
        for opt in options:
            if opt.value is not None and parse_fraction(opt.value) == target:
                winners.append(opt.id)
        return winners

    if kind == "text":
        if len(parts) != 2:
            raise ValueError(f"'text' check requires a target string: {check!r}")
        target_text = " ".join(parts[1].strip().lower().split())
        winners = []
        for opt in options:
            candidate_raw = opt.text if opt.text is not None else opt.label
            normalized = " ".join(candidate_raw.strip().lower().split())
            if normalized == target_text:
                winners.append(opt.id)
        return winners

    if kind == "visual_fraction":
        if len(parts) != 2:
            raise ValueError(f"'visual_fraction' check requires a target fraction: {check!r}")
        target = parse_fraction(parts[1])
        winners = []
        for opt in options:
            if opt.visual is None:
                continue
            validate_visual(opt.visual)
            if opt.visual.equal_parts and Fraction(opt.visual.shaded, opt.visual.parts) == target:
                winners.append(opt.id)
        return winners

    raise ValueError(f"Unknown check kind: {check!r}")


def resolve_correct_option_id(check: str, options: Sequence[OptionLike]) -> str:
    """Validate that exactly one option passes the check and return its ID."""
    winners = evaluate_options(check, options)
    if len(winners) != 1:
        raise ValueError(
            f"Check {check!r} must match exactly 1 option, matched {len(winners)}: {winners}"
        )
    return winners[0]
