from __future__ import annotations

from backend.app.content.loader import ContentBundle
from backend.app.engine.aggregate import aggregate_evidence
from backend.app.engine.clauses import split_clauses
from backend.app.engine.cues import AcceptedSpan, scan_rule_cues
from backend.app.engine.language import has_devanagari
from backend.app.engine.redaction import redact
from backend.app.engine.safety import check_safety
from backend.app.errors import ApiError
from backend.app.schemas.diagnosis import (
    CorrectnessOut,
    DiagnosisIn,
    DiagnosisOut,
    ExplanationOut,
)


def run_diagnosis(bundle: ContentBundle, body: DiagnosisIn) -> DiagnosisOut:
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

    candidates = sorted({o.maps_to for o in item.options if o.maps_to is not None})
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

    # Step 10-12: Aggregate
    findings, pattern_checks, not_confirmed, highlights = aggregate_evidence(
        bundle=bundle,
        candidates=candidates,
        selected_maps_to=selected_option.maps_to,
        accepted_spans=accepted_spans,
        negated_ids=scan_result.negated_misconceptions,
        verifier_ungrounded=set(),
        verifier_not_found=set(),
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
        mode="rules_only",
    )
