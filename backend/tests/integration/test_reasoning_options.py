from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_client(tmp_path: Path) -> TestClient:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text("<!doctype html><html></html>", encoding="utf-8")

    content_dir = tmp_path / "content"
    reviews_dir = tmp_path / "reviews"
    shutil.copytree(_REPO_ROOT / "content", content_dir)
    shutil.copytree(_REPO_ROOT / "docs" / "REVIEWS", reviews_dir)

    settings = Settings(
        frontend_dist_dir=dist_dir,
        content_dir=content_dir,
        reviews_dir=reviews_dir,
    )
    return TestClient(create_app(settings))


def test_items_expose_reasoning_options_without_internal_fields(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/api/v1/items")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 6
    for item in items:
        assert len(item["reasoning_options"]) == 4
        for ro in item["reasoning_options"]:
            assert set(ro.keys()) == {"id", "label"}


def test_reasoning_option_diagnosis_cases(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # 1. Correct answer + correct reasoning
    r1 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": None,
            "reasoning_option_id": "D01_R1",
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["correctness"]["is_correct"] is True
    assert d1["findings"] == []
    assert d1["pattern_checks"] == []
    assert d1["explanation"]["text"] is None
    assert d1["explanation"]["highlights"] == []

    # 2. Incorrect answer + misconception reasoning -> tentative pattern_check only
    r2 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": None,
            "reasoning_option_id": "D01_R2",
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["correctness"]["is_correct"] is False
    assert d2["findings"] == []
    assert len(d2["pattern_checks"]) == 1
    assert d2["pattern_checks"][0]["misconception_id"] == "M01"
    assert d2["explanation"]["highlights"] == []
    assert "more_reasoning_needed" in d2["notices"]

    # 3. Correct answer + misconception reasoning -> tentative pattern_check, zero findings
    r3 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": None,
            "reasoning_option_id": "D01_R2",
        },
    )
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["correctness"]["is_correct"] is True
    assert d3["findings"] == []
    assert len(d3["pattern_checks"]) == 1
    assert d3["pattern_checks"][0]["misconception_id"] == "M01"
    assert d3["explanation"]["text"] is None
    assert d3["explanation"]["highlights"] == []

    # 4. Correct answer + alternative reasoning -> no pattern_check, no finding
    r4 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": None,
            "reasoning_option_id": "D01_R3",
        },
    )
    assert r4.status_code == 200
    assert r4.json()["findings"] == []
    assert r4.json()["pattern_checks"] == []

    # 5. Unsure option (correct and incorrect answers)
    r5_correct = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": None,
            "reasoning_option_id": "D01_R4",
        },
    )
    assert r5_correct.status_code == 200
    assert r5_correct.json()["findings"] == []
    assert r5_correct.json()["pattern_checks"] == []

    r5_wrong = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": None,
            "reasoning_option_id": "D01_R4",
        },
    )
    assert r5_wrong.status_code == 200
    assert r5_wrong.json()["findings"] == []
    assert "more_reasoning_needed" in r5_wrong.json()["notices"]


def test_invalid_and_mismatched_reasoning_option_rejected(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # 6. Unknown reasoning_option_id
    bad = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": None,
            "reasoning_option_id": "DOES_NOT_EXIST",
        },
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "validation_failed"

    # 7. Reasoning option belonging to another item (D02_R2 submitted to D01)
    mismatch = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": None,
            "reasoning_option_id": "D02_R2",
        },
    )
    assert mismatch.status_code == 422
    assert mismatch.json()["error"]["code"] == "validation_failed"


def test_reasoning_option_does_not_override_free_text_finding_or_negation(
    tmp_path: Path,
) -> None:
    client = _make_client(tmp_path)

    # Correct answer + free-text M01 finding stays explanation_only even with D01_R2
    r1 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": "A bigger bottom number makes a fraction bigger.",
            "reasoning_option_id": "D01_R2",
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert len(d1["findings"]) == 1
    assert d1["findings"][0]["strength"] == "explanation_only"

    # Negated free-text explanation is not overridden by D01_R2
    r2 = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": "A bigger bottom number does not make a fraction bigger.",
            "reasoning_option_id": "D01_R2",
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["findings"] == []
    assert d2["pattern_checks"] == []
    assert d2["not_confirmed"] == [{"misconception_id": "M01", "reason": "negated"}]
