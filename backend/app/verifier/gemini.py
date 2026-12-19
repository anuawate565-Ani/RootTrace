from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import httpx

from backend.app.config import Settings
from backend.app.content.loader import ContentBundle
from backend.app.verifier.breaker import CircuitBreaker
from backend.app.verifier.schema import VerifierResponse, parse_verifier_response

logger = logging.getLogger("roottrace.verifier")

_ENDPOINT_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)


def _privacy_terms_verified(privacy_doc: Path) -> bool:
    if not privacy_doc.is_file():
        return False
    text = privacy_doc.read_text(encoding="utf-8", errors="ignore")
    return "Verified Gemini Data-Use Terms:" in text and "TODO" not in text


def is_verifier_gate_open(
    settings: Settings,
    bundle: ContentBundle,
    raw_trimmed_explanation: str,
    privacy_doc_path: Path | None = None,
) -> bool:
    """Check Section 2.6 verifier gate."""
    if not settings.llm_enabled:
        return False
    if not settings.gemini_api_key or not settings.gemini_model:
        return False

    demo_explanations = {
        dc.explanation.strip()
        for dc in bundle.demo_cases
        if dc.explanation is not None and dc.explanation.strip()
    }
    if raw_trimmed_explanation in demo_explanations:
        return True

    return bool(
        settings.llm_allow_real_student_data
        and settings.app_env != "production"
        and privacy_doc_path is not None
        and _privacy_terms_verified(privacy_doc_path)
    )


def call_gemini_verifier(
    settings: Settings,
    breaker: CircuitBreaker,
    system_prompt: str,
    redacted_text: str,
    candidates: list[tuple[str, str]],  # (misconception_id, statement)
    transport: httpx.BaseTransport | None = None,
) -> VerifierResponse | None:
    """Call Gemini REST endpoint once (with 1 retry on 429/503) and validate response."""
    if not breaker.allow_request():
        logger.info("verifier", extra={"provider": "gemini", "outcome": "circuit_open"})
        return None

    if not settings.gemini_api_key or not settings.gemini_model:
        return None

    url = _ENDPOINT_TEMPLATE.format(model=settings.gemini_model)
    candidate_lines = "\n".join(f"- {cid}: {stmt}" for cid, stmt in candidates)
    user_content = (
        f"Redacted student explanation:\n{redacted_text}\n\n"
        f"Candidate misconceptions:\n{candidate_lines}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_content}]}],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 300,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "x-goog-api-key": settings.gemini_api_key,
        "Content-Type": "application/json",
    }

    requested_ids = {cid for cid, _ in candidates}

    with httpx.Client(timeout=settings.llm_timeout_s, transport=transport) as client:
        for attempt in range(2):
            try:
                resp = client.post(url, json=payload, headers=headers)
            except httpx.HTTPError:
                breaker.record_failure()
                logger.info("verifier", extra={"provider": "gemini", "outcome": "network_error"})
                return None

            if resp.status_code in (429, 503) and attempt == 0:
                time.sleep(1.0)
                continue

            if resp.status_code != 200:
                breaker.record_failure()
                logger.info(
                    "verifier",
                    extra={"provider": "gemini", "outcome": f"http_{resp.status_code}"},
                )
                return None

            try:
                raw = resp.json()
                text_out = raw["candidates"][0]["content"]["parts"][0]["text"]
                if not isinstance(text_out, str):
                    raise ValueError("Non-string candidate text")
                parsed = parse_verifier_response(text_out, requested_ids)
                breaker.record_success()
                logger.info("verifier", extra={"provider": "gemini", "outcome": "ok"})
                return parsed
            except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
                breaker.record_failure()
                logger.info("verifier", extra={"provider": "gemini", "outcome": "invalid_output"})
                return None

    return None
