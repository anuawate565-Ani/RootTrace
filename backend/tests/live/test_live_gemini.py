from __future__ import annotations

import os
from pathlib import Path

import pytest

from backend.app.config import Settings
from backend.app.content.loader import load_content
from backend.app.engine.pipeline import run_diagnosis
from backend.app.schemas.diagnosis import DiagnosisIn

_REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.live
def test_live_gemini_verifier_if_configured() -> None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not set")
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    settings = Settings(
        app_env="demo",
        llm_enabled=True,
        gemini_api_key=api_key,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    )
    out = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="1/8 is greater because 8 is greater than 4.",
        ),
        settings=settings,
    )
    assert out.correctness is not None
