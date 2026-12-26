from __future__ import annotations

from pathlib import Path
from typing import Literal

import httpx

from backend.app.config import Settings
from backend.app.content.loader import ContentBundle
from backend.app.engine.aggregate import aggregate_evidence
from backend.app.engine.clauses import split_clauses
from backend.app.engine.cues import AcceptedSpan, scan_rule_cues
from backend.app.engine.grounding import ground_verifier_span
from backend.app.engine.language import has_devanagari
from backend.app.engine.negation import is_span_negated
from backend.app.engine.redaction import redact
from backend.app.engine.safety import check_safety
from backend.app.errors import ApiError
from backend.app.schemas.diagnosis import (
    CorrectnessOut,
    DiagnosisIn,
    DiagnosisOut,
    ExplanationOut,
)
from backend.app.verifier.breaker import CircuitBreaker
from backend.app.verifier.gemini import call_gemini_verifier, is_verifier_gate_open


def run_diagnosis(
    bundle: ContentBundle,
    body: DiagnosisIn,
    settings: Settings | None = None,
    breaker: CircuitBreaker | None = None,
    privacy_doc_path: Path | None = None,
    verifier_transport: httpx.BaseTransport | None = None,
) -> DiagnosisOut:
    """Execute the deterministic diagnosis pipeline (Section 6.1)."""
    item = bundle.items.get(body.item_id)
    if item is None:
        raise ApiError(422, "validation_failed", f"Unknown item_id: {body.item_id}")

    selected_option = next((o for o in item.options if o.id == body.option_id), None)
    if selected_option is None:
        raise ApiError(
            422,
            "validation_failed",
            f"Unknown option_id {body.option_id!r} for item {body.item_id!r}",
        )

    selected_reasoning = None
    if body.reasoning_option_id is not None:
        selected_reasoning = next(
            (ro for ro in item.reasoning_options if ro.id == body.reasoning_option_id),
            None,
        )
        if selected_reasoning is None:
            raise ApiError(
                422,
                "validation_failed",
                f"Unknown reasoning_option_id {body.reasoning_option_id!r} "
                f"for item {body.item_id!r}",
            )
    selected_reasoning_maps_to = selected_reasoning.maps_to if selected_reasoning else None

    explanation_raw = body.explanation.strip() if body.explanation is not None else ""
    if len(explanation_raw) > 500:
        raise ApiError(
            422,
            "validation_failed",
            "Explanation must be 500 characters or fewer.",
        )

    correct_option_id = bundle.item_correct_option[item.id]
    is_correct = selected_option.id == correct_option_id
    correctness = CorrectnessOut(is_correct=is_correct, correct_option_id=correct_option_id)

    candidates = sorted(
        {o.maps_to for o in item.options if o.maps_to is not None}
        | {ro.maps_to for ro in item.reasoning_options if ro.maps_to is not None}
    )
    notices: list[str] = []

    if not explanation_raw:
        findings, pattern_checks, not_confirmed, highlights = aggregate_evidence(
            bundle=bundle,
            candidates=candidates,
            selected_maps_to=selected_option.maps_to,
            accepted_spans=[],
            negated_ids=set(),
            verifier_ungrounded=set(),
            verifier_not_found=set(),
            selected_reasoning_maps_to=selected_reasoning_maps_to,
        )
        if not is_correct and not findings:
            notices.append("more_reasoning_needed")
        return DiagnosisOut(
            content_version=bundle.content_version,
            correctness=correctness,
            explanation=ExplanationOut(
                status="not_provided",
                text=None,
                redactions=[],
                highlights=highlights,
            ),
            findings=findings,
            pattern_checks=pattern_checks,
            not_confirmed=not_confirmed,
            notices=notices,
            safety_message=None,
            mode="rules_only",
        )

    # Step 4: Safety stop
    if check_safety(explanation_raw, bundle.safety_terms):
        return DiagnosisOut(
            content_version=bundle.content_version,
            correctness=None,
            explanation=ExplanationOut(
                status="safety_stop",
                text=None,
                redactions=[],
                highlights=[],
            ),
            findings=[],
            pattern_checks=[],
            not_confirmed=[],
            notices=[],
            safety_message=bundle.safety_message,
            mode="rules_only",
        )

    # Step 5: Language check
    if has_devanagari(explanation_raw):
        findings, pattern_checks, not_confirmed, highlights = aggregate_evidence(
            bundle=bundle,
            candidates=candidates,
            selected_maps_to=selected_option.maps_to,
            accepted_spans=[],
            negated_ids=set(),
            verifier_ungrounded=set(),
            verifier_not_found=set(),
            selected_reasoning_maps_to=selected_reasoning_maps_to,
        )
        notices.append("not_analysed_language")
        if not is_correct and not findings:
            notices.append("more_reasoning_needed")
        return DiagnosisOut(
            content_version=bundle.content_version,
            correctness=correctness,
            explanation=ExplanationOut(
                status="not_analysed_language",
                text=None,
                redactions=[],
                highlights=highlights,
            ),
            findings=findings,
            pattern_checks=pattern_checks,
            not_confirmed=not_confirmed,
            notices=notices,
            safety_message=None,
            mode="rules_only",
        )

    # Step 6: Redaction
    redacted_text, redaction_categories = redact(explanation_raw)
    if redaction_categories:
        notices.append("personal_details_removed")

    # Steps 7-8: Clause split & rule cue matching with masked negation
    clauses = split_clauses(redacted_text)
    scan_result = scan_rule_cues(
        redacted=redacted_text,
        clauses=clauses,
        candidates=set(candidates),
        cues=bundle.compiled_cues.get(item.id, []),
    )
    accepted_spans: list[AcceptedSpan] = list(scan_result.accepted)
    negated_ids: set[str] = set(scan_result.negated_misconceptions)
    verifier_ungrounded: set[str] = set()
    verifier_not_found: set[str] = set()
    mode: Literal["rules_only", "rules_plus_verifier"] = "rules_only"

    # Step 9: Optional Gemini verifier (M9)
    accepted_m_ids = {s.misconception_id for s in accepted_spans}
    remaining_candidates = [
        cid for cid in candidates if cid not in accepted_m_ids and cid not in negated_ids
    ]
    if settings is not None and settings.llm_enabled and remaining_candidates:
        if is_verifier_gate_open(settings, bundle, explanation_raw, privacy_doc_path):
            active_breaker = breaker or CircuitBreaker()
            candidate_pairs = [
                (cid, bundle.misconceptions[cid].statement) for cid in remaining_candidates
            ]
            verifier_resp = call_gemini_verifier(
                settings=settings,
                breaker=active_breaker,
                system_prompt=bundle.verifier_prompt,
                redacted_text=redacted_text,
                candidates=candidate_pairs,
                transport=verifier_transport,
            )
            if verifier_resp is None:
                notices.append("llm_unavailable")
            else:
                mode = "rules_plus_verifier"
                by_id = {r.id: r for r in verifier_resp.results}
                for cid in remaining_candidates:
                    res = by_id.get(cid)
                    if res is None or not res.present or not res.evidence:
                        verifier_not_found.add(cid)
                        continue
                    grounded = ground_verifier_span(redacted_text, res.evidence)
                    if grounded is None:
                        verifier_ungrounded.add(cid)
                        continue
                    start, end, matched_text = grounded
                    clause_idx = next(
                        (i for i, cl in enumerate(clauses) if cl.start <= start < cl.end),
                        None,
                    )
                    if clause_idx is not None and is_span_negated(
                        redacted_text, clauses, clause_idx, start, end
                    ):
                        negated_ids.add(cid)
                        continue
                    accepted_spans.append(
                        AcceptedSpan(
                            start=start,
                            end=end,
                            misconception_id=cid,
                            quote=matched_text,
                            source="verifier",
                        )
                    )
        else:
            notices.append("llm_skipped")

    # Step 10-12: Aggregate
    findings, pattern_checks, not_confirmed, highlights = aggregate_evidence(
        bundle=bundle,
        candidates=candidates,
        selected_maps_to=selected_option.maps_to,
        accepted_spans=accepted_spans,
        negated_ids=negated_ids,
        verifier_ungrounded=verifier_ungrounded,
        verifier_not_found=verifier_not_found,
        selected_reasoning_maps_to=selected_reasoning_maps_to,
    )

    if is_correct and findings:
        notices.append("explanation_conflicts_with_answer")
    if not is_correct and not findings:
        notices.append("more_reasoning_needed")

    return DiagnosisOut(
        content_version=bundle.content_version,
        correctness=correctness,
        explanation=ExplanationOut(
            status="analysed",
            text=redacted_text,
            redactions=redaction_categories,
            highlights=highlights,
        ),
        findings=findings,
        pattern_checks=pattern_checks,
        not_confirmed=not_confirmed,
        notices=notices,
        safety_message=None,
        mode=mode,
    )
