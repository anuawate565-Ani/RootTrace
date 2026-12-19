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


def test_get_exercise_hides_answers_hints_explanations(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/api/v1/exercises/E01")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == "E01"
    assert "hint" not in body
    assert "explanation" not in body
    assert "correct_option_id" not in body
    assert "check" not in body
    assert len(body["options"]) == 3

    not_found = client.get("/api/v1/exercises/E99")
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "not_found"


def test_exercise_attempt_flow(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # First wrong attempt -> hint only
    r1 = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "B", "attempt": 1})
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["correct"] is False
    assert b1["hint"]
    assert b1["explanation"] is None
    assert b1["correct_option_id"] is None

    # Second wrong attempt -> explanation + correct_option_id
    r2 = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "C", "attempt": 2})
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["correct"] is False
    assert b2["explanation"]
    assert b2["correct_option_id"] == "A"

    # Correct attempt -> explanation only
    r3 = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "A", "attempt": 1})
    assert r3.status_code == 200
    b3 = r3.json()
    assert b3["correct"] is True
    assert b3["explanation"]
    assert b3["hint"] is None


def test_exercise_validation_and_rate_limit(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    bad = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "A", "attempt": 3})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "validation_failed"

    for _ in range(60):
        ok = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "A", "attempt": 1})
        assert ok.status_code == 200
    r429 = client.post("/api/v1/exercises/E01/attempts", json={"option_id": "A", "attempt": 1})
    assert r429.status_code == 429
    assert r429.json()["error"]["code"] == "rate_limited"
