from __future__ import annotations

import json
import tomllib
from pathlib import Path

from api.index import app
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]


def test_vercel_entrypoint_serves_api_and_loads_content() -> None:
    client = TestClient(app)

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["counts"]["items"] == 6
    assert body["llm"]["enabled"] is False

    items = client.get("/api/v1/items")
    assert items.status_code == 200
    assert len(items.json()) == 6

    diag = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "A",
            "explanation": "1/8 is greater because 8 is greater than 4.",
        },
    )
    assert diag.status_code == 200
    assert diag.json()["findings"][0]["misconception_id"] == "M01"
    assert diag.json()["mode"] == "rules_only"

    nope = client.get("/api/v1/nope")
    assert nope.status_code == 404
    assert nope.json()["error"]["code"] == "not_found"


def test_vercel_config_and_runtime_dependencies() -> None:
    vercel_cfg = json.loads((_REPO_ROOT / "vercel.json").read_text(encoding="utf-8"))
    assert vercel_cfg["outputDirectory"] == "frontend/dist"
    assert "npm --prefix frontend run build" in vercel_cfg["buildCommand"]

    include_files = vercel_cfg["functions"]["api/index.py"]["includeFiles"]
    assert "content" in include_files
    assert "docs/REVIEWS" in include_files

    rewrites = vercel_cfg["rewrites"]
    assert rewrites[0] == {"source": "/api/:path*", "destination": "/api/index.py"}
    assert rewrites[1]["destination"] == "/index.html"

    pyproject = tomllib.loads(
        (_REPO_ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8")
    )
    runtime_deps: list[str] = pyproject["project"]["dependencies"]
    assert any(dep.startswith("httpx") for dep in runtime_deps)

    reqs = (_REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    for pkg in ("fastapi", "uvicorn", "pydantic", "pydantic-settings", "httpx"):
        assert pkg in reqs

    vercelignore = (_REPO_ROOT / ".vercelignore").read_text(encoding="utf-8")
    assert ".env" in vercelignore
    assert "docs/REVIEWS/" not in vercelignore
    assert "content/" not in vercelignore
