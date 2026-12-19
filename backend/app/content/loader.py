from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from backend.app.content.graph import validate_graph
from backend.app.content.models import (
    CompiledCue,
    Concept,
    ConceptsFile,
    DemoCase,
    DemoCasesFile,
    Exercise,
    ExercisesFile,
    Item,
    ItemsFile,
    Misconception,
    MisconceptionsFile,
    PrerequisiteEdge,
    SafetyTermsFile,
)
from backend.app.engine.mathcheck import parse_fraction, resolve_correct_option_id, validate_visual

_BOUNDARY_CHARS = (".", "!", ";", ":", ",")
_LITERAL_QMARK_RE = re.compile(r"\\\?")


def _validate_cue_pattern_no_boundaries(cue_id: str, pattern: str) -> None:
    for ch in _BOUNDARY_CHARS:
        if ch in pattern:
            raise ValueError(f"Cue {cue_id} contains clause boundary character {ch!r}")
    if _LITERAL_QMARK_RE.search(pattern):
        raise ValueError(f"Cue {cue_id} contains clause boundary character '?'")
    for word in _BOUNDARY_WORDS:
        if re.search(rf"\b{word}\b", pattern, re.IGNORECASE):
            raise ValueError(f"Cue {cue_id} contains clause boundary word {word!r}")


_BOUNDARY_WORDS = ("but", "so", "because", "however", "although", "while", "whereas")
_FORBIDDEN_STUDENT_PHRASES = ("wrong", "mistake", "you don't understand")
_PLACEHOLDER_RE = re.compile(r"\{(wrong_den|right_den|wrong_num|right_num)\}")


@dataclass(frozen=True)
class ContentBundle:
    content_version: str
    concepts: dict[str, Concept]
    edges: list[PrerequisiteEdge]
    misconceptions: dict[str, Misconception]
    items: dict[str, Item]
    item_correct_option: dict[str, str]
    exercises: dict[str, Exercise]
    exercise_correct_option: dict[str, str]
    demo_cases: list[DemoCase]
    compiled_cues: dict[str, list[CompiledCue]]  # item_id -> compiled cues
    safety_terms: list[str]
    safety_message: str
    verifier_prompt: str


def _parse_content_review_log(log_path: Path) -> dict[tuple[str, str], tuple[str, str, str]]:
    if not log_path.is_file():
        return {}
    entries: dict[tuple[str, str], tuple[str, str, str]] = {}
    for raw_line in log_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or line.startswith("| Entity") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 5:
            continue
        entity_type, entity_id, status, reviewer, reviewed_on = cells[:5]
        if entity_type and entity_id:
            entries[(entity_type.lower(), entity_id)] = (status, reviewer, reviewed_on)
    return entries


def _validate_review_status(
    entity_type: str,
    entity_id: str,
    status: str,
    reviewer: str | None,
    reviewed_on: object,
    review_log: dict[tuple[str, str], tuple[str, str, str]],
) -> None:
    if status != "reviewed":
        return
    if not reviewer or not reviewer.strip() or reviewed_on is None:
        raise ValueError(
            f"{entity_type} {entity_id} has status='reviewed' without reviewer and reviewed_on"
        )
    entry = review_log.get((entity_type.lower(), entity_id))
    if entry is None or entry[0] != "reviewed":
        raise ValueError(f"{entity_type} {entity_id} is missing from content-review-log.md")
    if entry[1] != reviewer.strip() or entry[2] != str(reviewed_on):
        raise ValueError(
            f"{entity_type} {entity_id} reviewer/date does not match content-review-log.md"
        )


def _check_student_copy(label: str, text: str) -> None:
    lowered = text.lower()
    for phrase in _FORBIDDEN_STUDENT_PHRASES:
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            raise ValueError(f"{label} contains forbidden student-facing phrase {phrase!r}")
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    if sentences:
        counts = [len(re.findall(r"\b[\w'’‘/-]+\b", s)) for s in sentences]
        avg_words = sum(counts) / len(counts)
        max_words = max(counts)
        if avg_words > 15.0 or max_words > 20:
            raise ValueError(
                f"{label} exceeds reading-level sentence word limits "
                f"(avg={avg_words:.1f} <= 15, max={max_words} <= 20)"
            )


def _expand_cue_pattern(
    cue_id: str,
    raw_pattern: str,
    item: Item,
    correct_option_id: str,
    misconception_id: str,
) -> str:
    placeholders = _PLACEHOLDER_RE.findall(raw_pattern)
    if not placeholders:
        return raw_pattern

    right_opt = next(opt for opt in item.options if opt.id == correct_option_id)
    wrong_opts = [opt for opt in item.options if opt.maps_to == misconception_id]
    if not wrong_opts or right_opt.value is None or wrong_opts[0].value is None:
        raise ValueError(
            f"Cue {cue_id} uses fraction placeholder(s) {placeholders} not available on {item.id}"
        )

    right_frac = parse_fraction(right_opt.value)
    wrong_frac = parse_fraction(wrong_opts[0].value)
    replacements = {
        "wrong_den": re.escape(str(wrong_frac.denominator)),
        "right_den": re.escape(str(right_frac.denominator)),
        "wrong_num": re.escape(str(wrong_frac.numerator)),
        "right_num": re.escape(str(right_frac.numerator)),
    }
    return _PLACEHOLDER_RE.sub(lambda m: replacements[m.group(1)], raw_pattern)


def _normalize_cue_pattern(pattern: str) -> str:
    # Allow apostrophes to match ', ’, or ‘ and dashes to match -, –, or —
    pattern = re.sub(r"['’‘]", "['’‘]", pattern)
    pattern = re.sub(r"(?<!\[)[-–—](?!\])", "[-–—]", pattern)
    return pattern


def load_content(content_dir: Path, reviews_dir: Path | None = None) -> ContentBundle:
    """Load and validate all RootTrace content files against specification rules."""
    version_data = json.loads((content_dir / "version.json").read_text(encoding="utf-8"))
    content_version = version_data["content_version"]

    concepts_file = ConceptsFile.model_validate_json(
        (content_dir / "concepts.json").read_text(encoding="utf-8")
    )
    misconceptions_file = MisconceptionsFile.model_validate_json(
        (content_dir / "misconceptions.json").read_text(encoding="utf-8")
    )
    items_file = ItemsFile.model_validate_json(
        (content_dir / "items.json").read_text(encoding="utf-8")
    )
    exercises_file = ExercisesFile.model_validate_json(
        (content_dir / "exercises.json").read_text(encoding="utf-8")
    )
    demo_cases_file = DemoCasesFile.model_validate_json(
        (content_dir / "demo_cases.json").read_text(encoding="utf-8")
    )
    safety_terms_file = SafetyTermsFile.model_validate_json(
        (content_dir / "safety" / "terms.json").read_text(encoding="utf-8")
    )
    safety_message = (content_dir / "safety" / "message.md").read_text(encoding="utf-8").strip()
    _check_student_copy("Safety message", safety_message)
    verifier_prompt = (
        (content_dir / "prompts" / "verifier_v1.txt").read_text(encoding="utf-8").strip()
    )

    graph_log_path = (reviews_dir / "graph-review-log.md") if reviews_dir else None
    content_log = (
        _parse_content_review_log(reviews_dir / "content-review-log.md") if reviews_dir else {}
    )

    concepts_map = {c.id: c for c in concepts_file.concepts}
    validate_graph(concepts_file.concepts, concepts_file.edges, graph_log_path)

    misconceptions_map = {m.id: m for m in misconceptions_file.misconceptions}
    items_map = {i.id: i for i in items_file.items}
    exercises_map = {e.id: e for e in exercises_file.exercises}

    # Validate items
    item_correct_option: dict[str, str] = {}
    for item in items_file.items:
        _validate_review_status(
            "item", item.id, item.status, item.reviewer, item.reviewed_on, content_log
        )
        _check_student_copy(f"Item {item.id} stem", item.stem)
        if item.observed_concept not in concepts_map:
            raise ValueError(f"Item {item.id} unknown observed_concept {item.observed_concept!r}")
        if not (2 <= len(item.options) <= 3):
            raise ValueError(f"Item {item.id} must have 2-3 options")
        opt_ids = [o.id for o in item.options]
        if len(set(opt_ids)) != len(opt_ids):
            raise ValueError(f"Item {item.id} has duplicate option IDs")
        if item.visual is not None:
            validate_visual(item.visual)
        for opt in item.options:
            if opt.visual is not None:
                validate_visual(opt.visual)
            if opt.maps_to is not None:
                if opt.maps_to not in misconceptions_map:
                    raise ValueError(
                        f"Item {item.id} option {opt.id} unknown maps_to {opt.maps_to!r}"
                    )
                if misconceptions_map[opt.maps_to].item_id != item.id:
                    raise ValueError(
                        f"Item {item.id} option {opt.id} maps_to {opt.maps_to} belongs to "
                        f"different item"
                    )
        candidates = {o.maps_to for o in item.options if o.maps_to is not None}
        ro_ids = [ro.id for ro in item.reasoning_options]
        if len(set(ro_ids)) != len(ro_ids):
            raise ValueError(f"Item {item.id} has duplicate reasoning_option IDs")
        for ro in item.reasoning_options:
            _check_student_copy(f"Item {item.id} reasoning_option {ro.id}", ro.label)
            if ro.maps_to is not None:
                if ro.kind != "misconception":
                    raise ValueError(
                        f"Item {item.id} reasoning_option {ro.id} with kind={ro.kind!r} "
                        "cannot map to a misconception"
                    )
                if ro.maps_to not in misconceptions_map:
                    raise ValueError(
                        f"Item {item.id} reasoning_option {ro.id} unknown maps_to {ro.maps_to!r}"
                    )
                if misconceptions_map[ro.maps_to].item_id != item.id:
                    raise ValueError(
                        f"Item {item.id} reasoning_option {ro.id} maps_to {ro.maps_to} "
                        "belongs to different item"
                    )
                candidates.add(ro.maps_to)
        if len(candidates) > 4:
            raise ValueError(f"Item {item.id} has more than 4 candidate misconceptions")
        item_correct_option[item.id] = resolve_correct_option_id(item.check, item.options)

    # Validate exercises
    exercise_correct_option: dict[str, str] = {}
    for ex in exercises_file.exercises:
        _validate_review_status(
            "exercise", ex.id, ex.status, ex.reviewer, ex.reviewed_on, content_log
        )
        if ex.misconception_id not in misconceptions_map:
            raise ValueError(f"Exercise {ex.id} unknown misconception_id {ex.misconception_id!r}")
        if len(ex.options) != 3:
            raise ValueError(f"Exercise {ex.id} must have exactly 3 options")
        if len(ex.hint) > 200:
            raise ValueError(f"Exercise {ex.id} hint exceeds 200 characters")
        if len(ex.explanation) > 400:
            raise ValueError(f"Exercise {ex.id} explanation exceeds 400 characters")
        _check_student_copy(f"Exercise {ex.id} prompt", ex.prompt)
        _check_student_copy(f"Exercise {ex.id} hint", ex.hint)
        _check_student_copy(f"Exercise {ex.id} explanation", ex.explanation)
        if ex.visual is not None:
            validate_visual(ex.visual)
        for ex_opt in ex.options:
            if ex_opt.visual is not None:
                validate_visual(ex_opt.visual)
        exercise_correct_option[ex.id] = resolve_correct_option_id(ex.check, ex.options)

    # Validate misconceptions & compile cues
    compiled_cues: dict[str, list[CompiledCue]] = {i.id: [] for i in items_file.items}
    for m in misconceptions_file.misconceptions:
        _validate_review_status(
            "misconception", m.id, m.status, m.reviewer, m.reviewed_on, content_log
        )
        if m.observed_concept not in concepts_map:
            raise ValueError(
                f"Misconception {m.id} unknown observed_concept {m.observed_concept!r}"
            )
        if m.suspected_gap not in concepts_map:
            raise ValueError(f"Misconception {m.id} unknown suspected_gap {m.suspected_gap!r}")
        if m.item_id not in items_map:
            raise ValueError(f"Misconception {m.id} unknown item_id {m.item_id!r}")
        if m.exercise_id not in exercises_map:
            raise ValueError(f"Misconception {m.id} unknown exercise_id {m.exercise_id!r}")
        if exercises_map[m.exercise_id].misconception_id != m.id:
            raise ValueError(f"Misconception {m.id} exercise {m.exercise_id} mismatch")
        if len(m.student_message) > 200:
            raise ValueError(f"Misconception {m.id} student_message exceeds 200 characters")
        if len(m.teacher_note) > 240:
            raise ValueError(f"Misconception {m.id} teacher_note exceeds 240 characters")
        _check_student_copy(f"Misconception {m.id} student_message", m.student_message)

        applicable_count = 0
        item = items_map[m.item_id]
        for cue in m.cues:
            _validate_cue_pattern_no_boundaries(cue.id, cue.pattern)
            if cue.scope is None or item.id in cue.scope:
                applicable_count += 1
                expanded = _expand_cue_pattern(
                    cue.id, cue.pattern, item, item_correct_option[item.id], m.id
                )
                normalized = _normalize_cue_pattern(expanded)
                compiled_cues[item.id].append(
                    CompiledCue(
                        id=cue.id,
                        misconception_id=m.id,
                        pattern_text=expanded,
                        regex=re.compile(normalized, re.IGNORECASE),
                    )
                )
        if applicable_count < 3:
            raise ValueError(
                f"Misconception {m.id} has {applicable_count} applicable cues for {item.id}, "
                f"expected at least 3"
            )

    # Every misconception has exactly one exercise
    ex_per_m = {m.id: 0 for m in misconceptions_file.misconceptions}
    for ex in exercises_file.exercises:
        ex_per_m[ex.misconception_id] += 1
    for mid, count in ex_per_m.items():
        if count != 1:
            raise ValueError(f"Misconception {mid} must have exactly 1 exercise, found {count}")

    return ContentBundle(
        content_version=content_version,
        concepts=concepts_map,
        edges=concepts_file.edges,
        misconceptions=misconceptions_map,
        items=items_map,
        item_correct_option=item_correct_option,
        exercises=exercises_map,
        exercise_correct_option=exercise_correct_option,
        demo_cases=demo_cases_file.demo_cases,
        compiled_cues=compiled_cues,
        safety_terms=safety_terms_file.terms,
        safety_message=safety_message,
        verifier_prompt=verifier_prompt,
    )
