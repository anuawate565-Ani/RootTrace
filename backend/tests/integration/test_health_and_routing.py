from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app


def _make_client(tmp_path: Path, secret_key: str | None = None) -> TestClient:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>RootTrace SPA</div></body></html>",
        encoding="utf-8",
    )
    settings = Settings(
        frontend_dist_dir=dist_dir,
        gemini_api_key=secret_key,
        gemini_model="gemini-2.5-flash" if secret_key else "",
    )
    return TestClient(create_app(settings))


def test_health_returns_200_without_secrets(tmp_path: Path) -> None:
    secret = "AIzaSySecretTestKey12345"
    client = _make_client(tmp_path, secret_key=secret)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["content_version"] == "2026.12-draft"
    assert body["measurement"] == {"accuracy": "not measured"}
    assert body["llm"] == {
        "enabled": False,
        "configured": True,
        "real_student_data_allowed": False,
    }
    assert secret not in resp.text


def test_spa_route_returns_html(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/questions/D01")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "RootTrace SPA" in resp.text


def test_unknown_api_route_returns_error_envelope(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/api/v1/nope")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "not_found"
    assert isinstance(body["error"]["message"], str)
    assert body["error"]["request_id"]


def test_access_logs_are_json_and_exclude_request_bodies(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    client = _make_client(tmp_path)
    planted_email = "student.private@example.com"
    resp = client.post(
        "/api/v1/nope",
        json={"explanation": f"Contact me at {planted_email}"},
    )
    assert resp.status_code == 404
    captured = capsys.readouterr()
    log_lines = [line for line in captured.out.strip().splitlines() if line]
    assert len(log_lines) == 1
    parsed = json.loads(log_lines[0])
    assert parsed["route"] == "/api/v1/nope"
    assert parsed["status"] == 404
    assert isinstance(parsed["latency_ms"], float)
    assert parsed["request_id"]
    assert planted_email not in captured.out
