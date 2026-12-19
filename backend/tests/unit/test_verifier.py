from __future__ import annotations

import json
from pathlib import Path

import httpx

from backend.app.config import Settings
from backend.app.content.loader import load_content
from backend.app.engine.pipeline import run_diagnosis
from backend.app.schemas.diagnosis import DiagnosisIn, NotConfirmedOut
from backend.app.verifier.breaker import CircuitBreaker

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _mock_transport(status_code: int, payload: dict[str, object]) -> httpx.MockTransport:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=status_code, json=payload)

    return httpx.MockTransport(handler)


def _gemini_ok_body(results: list[dict[str, object]]) -> dict[str, object]:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": json.dumps({"results": results})},
                    ]
                }
            }
        ]
    }


def test_llm_disabled_matches_rules_only_exactly() -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    settings = Settings(llm_enabled=False)
    out = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="1/8 is greater because 8 is greater than 4.",
        ),
        settings=settings,
    )
    assert out.mode == "rules_only"
    assert out.findings[0].quote == "8 is greater than 4"


def test_verifier_gate_skips_real_text_when_not_allowed(tmp_path: Path) -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    settings = Settings(
        llm_enabled=True,
        gemini_api_key="test-key",
        gemini_model="gemini-2.5-flash",
        llm_allow_real_student_data=False,
    )
    out = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="Non-demo paraphrase that eight beats four.",
        ),
        settings=settings,
        privacy_doc_path=tmp_path / "PRIVACY.md",
    )
    assert out.mode == "rules_only"
    assert "llm_skipped" in out.notices


def test_verifier_accepts_grounded_span_and_rejects_ungrounded_and_negated(
    tmp_path: Path,
) -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    privacy_doc = tmp_path / "PRIVACY.md"
    privacy_doc.write_text("Verified Gemini Data-Use Terms: 2026-12-19", encoding="utf-8")

    settings = Settings(
        app_env="demo",
        llm_enabled=True,
        llm_allow_real_student_data=True,
        gemini_api_key="test-key",
        gemini_model="gemini-2.5-flash",
    )

    # 1. Valid grounded 3+ token span
    transport_ok = _mock_transport(
        200,
        _gemini_ok_body([{"id": "M01", "present": True, "evidence": "eight beats four easily"}]),
    )
    out_ok = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="I think eight beats four easily here.",
        ),
        settings=settings,
        privacy_doc_path=privacy_doc,
        verifier_transport=transport_ok,
    )
    assert out_ok.mode == "rules_plus_verifier"
    assert len(out_ok.findings) == 1
    assert out_ok.findings[0].quote == "eight beats four easily"
    assert out_ok.explanation.highlights[0].source == "verifier"

    # 2. Ungrounded (missing from text) -> ungrounded
    transport_ungrounded = _mock_transport(
        200,
        _gemini_ok_body([{"id": "M01", "present": True, "evidence": "words not in explanation"}]),
    )
    out_ung = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="I picked this option today.",
        ),
        settings=settings,
        privacy_doc_path=privacy_doc,
        verifier_transport=transport_ungrounded,
    )
    assert out_ung.findings == []
    assert out_ung.not_confirmed == [NotConfirmedOut(misconception_id="M01", reason="ungrounded")]

    # 3. Negated verifier span -> negated
    transport_neg = _mock_transport(
        200,
        _gemini_ok_body([{"id": "M01", "present": True, "evidence": "eight beats four easily"}]),
    )
    out_neg = run_diagnosis(
        bundle,
        DiagnosisIn(
            item_id="D01",
            option_id="A",
            explanation="It is not true that eight beats four easily.",
        ),
        settings=settings,
        privacy_doc_path=privacy_doc,
        verifier_transport=transport_neg,
    )
    assert out_neg.findings == []
    assert out_neg.not_confirmed == [NotConfirmedOut(misconception_id="M01", reason="negated")]


def test_verifier_malformed_output_and_circuit_breaker(tmp_path: Path) -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    privacy_doc = tmp_path / "PRIVACY.md"
    privacy_doc.write_text("Verified Gemini Data-Use Terms: 2026-12-19", encoding="utf-8")

    settings = Settings(
        app_env="demo",
        llm_enabled=True,
        llm_allow_real_student_data=True,
        gemini_api_key="test-key",
        gemini_model="gemini-2.5-flash",
    )
    breaker = CircuitBreaker(failure_threshold=3, cooldown_seconds=120.0)
    bad_transport = _mock_transport(200, {"candidates": [{"content": {"parts": [{"text": "{"}]}}]})

    for _ in range(3):
        out = run_diagnosis(
            bundle,
            DiagnosisIn(item_id="D01", option_id="A", explanation="Some paraphrase here."),
            settings=settings,
            breaker=breaker,
            privacy_doc_path=privacy_doc,
            verifier_transport=bad_transport,
        )
        assert out.mode == "rules_only"
        assert "llm_unavailable" in out.notices

    assert breaker.allow_request() is False
