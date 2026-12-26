from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_client(tmp_path: Path, safety_terms: list[str] | None = None) -> TestClient:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text("<!doctype html><html></html>", encoding="utf-8")

    content_dir = tmp_path / "content"
    reviews_dir = tmp_path / "reviews"
    shutil.copytree(_REPO_ROOT / "content", content_dir)
    shutil.copytree(_REPO_ROOT / "docs" / "REVIEWS", reviews_dir)

    if safety_terms is not None:
        (content_dir / "safety" / "terms.json").write_text(
            json.dumps({"status": "test", "note": "fixture", "terms": safety_terms}),
            encoding="utf-8",
        )

    settings = Settings(
        frontend_dist_dir=dist_dir,
        content_dir=content_dir,
        reviews_dir=reviews_dir,
    )
    return TestClient(create_app(settings))


def test_items_and_demo_cases_hide_answers(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    items_resp = client.get("/api/v1/items")
    assert items_resp.status_code == 200
    items = items_resp.json()
    assert len(items) == 6
    for item in items:
        for opt in item["options"]:
            assert "maps_to" not in opt
            assert "is_correct" not in opt

    demo_resp = client.get("/api/v1/demo-cases")
    assert demo_resp.status_code == 200
    demos = demo_resp.json()
    d01_demos = [d["id"] for d in demos if d["item_id"] == "D01"]
    assert d01_demos == ["A", "B", "C"]
    assert {d["item_id"] for d in demos} == {"D01", "D02", "D03", "D04", "D05", "D06"}


def test_case_a_positive_diagnosis(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": "1/8 is greater because 8 is greater than 4.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"] == {"is_correct": False, "correct_option_id": "B"}
    assert data["explanation"]["status"] == "analysed"
    assert len(data["findings"]) == 1
    f = data["findings"][0]
    assert f["misconception_id"] == "M01"
    assert f["strength"] == "choice_and_explanation"
    assert f["strength_label"] == "Seen in your answer and your explanation"
    assert f["quote"] == "8 is greater than 4"
    text = data["explanation"]["text"]
    assert text[f["span"]["start"] : f["span"]["end"]] == f["quote"]
    assert f["trace"]["status"] == "no_reviewed_path"
    assert f["trace"]["message"] == "No reviewed prerequisite path is available yet."
    assert f["exercise_id"] == "E01"
    assert data["mode"] == "rules_only"


def test_case_b_negated(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": "A bigger bottom number does not make a fraction bigger.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"]["is_correct"] is True
    assert data["findings"] == []
    assert data["not_confirmed"] == [{"misconception_id": "M01", "reason": "negated"}]


def test_case_c_choice_only(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={"item_id": "D01", "option_id": "A", "explanation": None},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"]["is_correct"] is False
    assert data["explanation"]["status"] == "not_provided"
    assert data["findings"] == []
    assert len(data["pattern_checks"]) == 1
    assert data["pattern_checks"][0]["misconception_id"] == "M01"
    assert "more_reasoning_needed" in data["notices"]


def test_case_d_explanation_conflicts_with_answer(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": "A bigger bottom number makes a fraction bigger.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"]["is_correct"] is True
    assert len(data["findings"]) == 1
    assert data["findings"][0]["strength"] == "explanation_only"
    assert "explanation_conflicts_with_answer" in data["notices"]


def test_case_e_devanagari_skipped(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={"item_id": "D01", "option_id": "A", "explanation": "आठ बड़ा है"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["explanation"]["status"] == "not_analysed_language"
    assert data["explanation"]["text"] is None
    assert data["findings"] == []
    assert len(data["pattern_checks"]) == 1
    assert "not_analysed_language" in data["notices"]
    assert "more_reasoning_needed" in data["notices"]


def test_decision_1_two_token_rule_cues_retained(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    # M05: "different sizes" (2 tokens)
    r1 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D05",
            "option_id": "B",
            "explanation": "It can have different sizes.",
        },
    )
    assert r1.status_code == 200
    assert r1.json()["findings"][0]["quote"] == "different sizes"

    # M01: "bigger bottom" (2 tokens)
    r2 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": "It has a bigger bottom.",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["findings"][0]["quote"] == "bigger bottom"


def test_masked_negation_for_m05(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r1 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D05",
            "option_id": "B",
            "explanation": "pieces don't need to be the same",
        },
    )
    assert len(r1.json()["findings"]) == 1
    assert r1.json()["findings"][0]["misconception_id"] == "M05"

    r2 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D05",
            "option_id": "B",
            "explanation": "it is not true that pieces don't need to be the same",
        },
    )
    assert r2.json()["findings"] == []
    assert r2.json()["not_confirmed"] == [{"misconception_id": "M05", "reason": "negated"}]


def test_negation_cannot_and_contractions_d01_and_d05(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    negated_cases = [
        ("D01", "B", "M01", "A bigger bottom number cannot make a fraction bigger."),
        ("D01", "A", "M01", "A bigger bottom number can't make a fraction bigger."),
        ("D01", "B", "M01", "A bigger bottom number can\u2019t make a fraction bigger."),
        ("D01", "B", "M01", "A bigger bottom number does not make a fraction bigger."),
        ("D05", "A", "M05", "Pieces cannot have different sizes to show 1/3."),
        ("D05", "B", "M05", "Pieces can't have different sizes to show 1/3."),
        ("D05", "A", "M05", "Pieces can\u2019t have different sizes to show 1/3."),
        ("D05", "A", "M05", "Pieces does not work with different sizes to show 1/3."),
    ]
    for item_id, option_id, expected_misc, explanation in negated_cases:
        resp = client.post(
            "/api/v1/diagnoses",
            json={
                "item_id": item_id,
                "option_id": option_id,
                "explanation": explanation,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["findings"] == [], f"Unexpected finding for {explanation!r}"
        assert body["not_confirmed"] == [{"misconception_id": expected_misc, "reason": "negated"}]

    # Positive misconception statements still produce expected grounded findings
    for item_id, option_id, expected_misc, explanation, expected_quote in [
        ("D01", "A", "M01", "1/8 is greater because 8 is greater than 4.", "8 is greater than 4"),
        (
            "D05",
            "B",
            "M05",
            "Bar B shows 1/3 because pieces can have different sizes.",
            "different sizes",
        ),
    ]:
        pos_resp = client.post(
            "/api/v1/diagnoses",
            json={
                "item_id": item_id,
                "option_id": option_id,
                "explanation": explanation,
            },
        )
        assert pos_resp.status_code == 200
        pos_body = pos_resp.json()
        assert len(pos_body["findings"]) == 1
        assert pos_body["findings"][0]["misconception_id"] == expected_misc
        assert pos_body["findings"][0]["quote"] == expected_quote


def test_safety_stop_returns_no_analysis_and_no_log_leak(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    client = _make_client(tmp_path, safety_terms=["fixture_unsafe_term"])
    resp = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": "This has fixture_unsafe_term inside and email a@b.com",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"] is None
    assert data["explanation"]["status"] == "safety_stop"
    assert data["explanation"]["text"] is None
    assert data["findings"] == []
    assert data["pattern_checks"] == []
    assert "trusted adult" in data["safety_message"]
    assert "fixture_unsafe_term" not in resp.text

    out = capsys.readouterr().out
    assert "fixture_unsafe_term" not in out
    assert "a@b.com" not in out


def test_error_envelopes_422_413_429(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    # 422 extra field
    r422 = client.post(
        "/api/v1/diagnoses",
        json={"item_id": "D01", "option_id": "A", "extra": 1},
    )
    assert r422.status_code == 422
    assert r422.json()["error"]["code"] == "validation_failed"

    # 413 > 4 KB
    r413 = client.post(
        "/api/v1/diagnoses",
        json={"item_id": "D01", "option_id": "A", "explanation": "x" * 5000},
    )
    assert r413.status_code == 413
    assert r413.json()["error"]["code"] == "payload_too_large"

    # 429 rate limit (> 30/min per IP for shared school NAT tolerance)
    for _ in range(30):
        ok = client.post("/api/v1/diagnoses", json={"item_id": "D01", "option_id": "B"})
        assert ok.status_code == 200
    r429 = client.post("/api/v1/diagnoses", json={"item_id": "D01", "option_id": "B"})
    assert r429.status_code == 429
    assert r429.json()["error"]["code"] == "rate_limited"


def test_d02_prefers_longest_overlapping_quote_at_earliest_start(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D02",
            "option_id": "A",
            "explanation": "3/8 has a bigger top number because 3 is greater than 2.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["correctness"] == {"is_correct": False, "correct_option_id": "B"}
    assert len(data["findings"]) == 1
    assert data["findings"][0]["misconception_id"] == "M02"
    assert data["findings"][0]["quote"] == "bigger top number"
    assert data["findings"][0]["exercise_id"] == "E02"
