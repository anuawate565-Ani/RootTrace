from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from backend.app.content.loader import load_content

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONTENT_DIR = _REPO_ROOT / "content"
_REVIEWS_DIR = _REPO_ROOT / "docs" / "REVIEWS"


def test_default_content_loads_cleanly() -> None:
    bundle = load_content(_CONTENT_DIR, _REVIEWS_DIR)
    assert bundle.content_version == "2026.12-draft"
    assert len(bundle.concepts) == 6
    assert len(bundle.misconceptions) == 6
    assert len(bundle.items) == 6
    assert len(bundle.exercises) == 6
    assert bundle.item_correct_option == {
        "D01": "B",
        "D02": "B",
        "D03": "A",
        "D04": "B",
        "D05": "A",
        "D06": "B",
    }


def _copy_content_and_reviews(tmp_path: Path) -> tuple[Path, Path]:
    content_dst = tmp_path / "content"
    reviews_dst = tmp_path / "reviews"
    shutil.copytree(_CONTENT_DIR, content_dst)
    shutil.copytree(_REVIEWS_DIR, reviews_dst)
    return content_dst, reviews_dst


def _break_no_correct_option(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    data["items"][3]["check"] = "equals 9/10"  # D04 has no 9/10
    (content_dir / "items.json").write_text(json.dumps(data), encoding="utf-8")


def _break_two_correct_options(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    data["items"][3]["options"][2]["value"] = "5/6"  # D04 now has two 5/6
    (content_dir / "items.json").write_text(json.dumps(data), encoding="utf-8")


def _break_unknown_maps_to(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    data["items"][0]["options"][0]["maps_to"] = "M99"
    (content_dir / "items.json").write_text(json.dumps(data), encoding="utf-8")


def _break_cycle_in_graph(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "concepts.json").read_text(encoding="utf-8"))
    data["edges"].append(
        {
            "from": "F5",
            "to": "F1",
            "rationale": "cycle",
            "status": "draft",
            "reviewers": [],
            "reviewed_on": None,
        }
    )
    (content_dir / "concepts.json").write_text(json.dumps(data), encoding="utf-8")


def _break_approved_one_reviewer(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "concepts.json").read_text(encoding="utf-8"))
    data["edges"][0]["status"] = "approved"
    data["edges"][0]["reviewers"] = [{"name": "Alice", "role": "teacher"}]
    data["edges"][0]["reviewed_on"] = "2026-12-19"
    (content_dir / "concepts.json").write_text(json.dumps(data), encoding="utf-8")


def _break_approved_missing_from_log(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "concepts.json").read_text(encoding="utf-8"))
    data["edges"][0]["status"] = "approved"
    data["edges"][0]["reviewers"] = [
        {"name": "Alice", "role": "teacher"},
        {"name": "Bob", "role": "reviewer"},
    ]
    data["edges"][0]["reviewed_on"] = "2026-12-19"
    (content_dir / "concepts.json").write_text(json.dumps(data), encoding="utf-8")


def _break_more_than_four_candidates(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    data["items"][0]["options"].extend(
        [
            {"id": "C", "label": "1/6", "value": "1/6", "maps_to": "M02"},
            {"id": "D", "label": "1/7", "value": "1/7", "maps_to": "M03"},
            {"id": "E", "label": "1/9", "value": "1/9", "maps_to": "M04"},
            {"id": "F", "label": "1/10", "value": "1/10", "maps_to": "M05"},
        ]
    )
    (content_dir / "items.json").write_text(json.dumps(data), encoding="utf-8")


def _break_fewer_than_three_cues(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "misconceptions.json").read_text(encoding="utf-8"))
    data["misconceptions"][0]["cues"] = data["misconceptions"][0]["cues"][:2]
    (content_dir / "misconceptions.json").write_text(json.dumps(data), encoding="utf-8")


def _break_missing_placeholder_on_item(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "misconceptions.json").read_text(encoding="utf-8"))
    # M03 belongs to D03 which uses text options, not fraction values
    data["misconceptions"][2]["cues"][0]["pattern"] = "{wrong_den} is bigger"
    (content_dir / "misconceptions.json").write_text(json.dumps(data), encoding="utf-8")


def _break_over_length_hint(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "exercises.json").read_text(encoding="utf-8"))
    data["exercises"][0]["hint"] = "x" * 201
    (content_dir / "exercises.json").write_text(json.dumps(data), encoding="utf-8")


def _break_cue_boundary_word(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "misconceptions.json").read_text(encoding="utf-8"))
    data["misconceptions"][0]["cues"][0]["pattern"] = "bigger bottom because eight"
    (content_dir / "misconceptions.json").write_text(json.dumps(data), encoding="utf-8")


def _break_sentence_word_limit(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "misconceptions.json").read_text(encoding="utf-8"))
    data["misconceptions"][0]["student_message"] = (
        "Your explanation suggests one two three four five six seven eight nine ten "
        "eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen."
    )
    (content_dir / "misconceptions.json").write_text(json.dumps(data), encoding="utf-8")


def _break_non_misconception_reasoning_mapping(content_dir: Path, _reviews: Path) -> None:
    data = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    data["items"][0]["reasoning_options"][0]["maps_to"] = "M01"
    (content_dir / "items.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize(
    ("mutator", "expected_error"),
    [
        (_break_no_correct_option, "must match exactly 1 option, matched 0"),
        (_break_two_correct_options, "must match exactly 1 option, matched 2"),
        (_break_unknown_maps_to, "unknown maps_to"),
        (_break_cycle_in_graph, "Cycle detected"),
        (_break_approved_one_reviewer, "at least two distinct reviewers"),
        (_break_approved_missing_from_log, "missing from graph-review-log.md"),
        (_break_more_than_four_candidates, "2-3 options"),
        (_break_fewer_than_three_cues, "expected at least 3"),
        (_break_missing_placeholder_on_item, "fraction placeholder"),
        (_break_over_length_hint, "hint exceeds 200 characters"),
        (_break_cue_boundary_word, "clause boundary word"),
        (_break_sentence_word_limit, "reading-level sentence word limits"),
        (_break_non_misconception_reasoning_mapping, "cannot map to a misconception"),
    ],
)
def test_broken_content_fixtures_fail_with_specific_message(
    tmp_path: Path, mutator: object, expected_error: str
) -> None:
    content_dir, reviews_dir = _copy_content_and_reviews(tmp_path)
    assert callable(mutator)
    mutator(content_dir, reviews_dir)
    with pytest.raises(ValueError, match=expected_error):
        load_content(content_dir, reviews_dir)
