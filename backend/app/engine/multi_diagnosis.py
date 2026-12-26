from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Literal

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import Settings
from backend.app.content.loader import ContentBundle
from backend.app.db.models import Concept, ConceptEdge, MisconceptionPattern, Question
from backend.app.engine.clauses import split_clauses
from backend.app.engine.grounding import ground_verifier_span
from backend.app.engine.language import has_devanagari
from backend.app.engine.negation import is_span_negated
from backend.app.engine.redaction import redact
from backend.app.engine.safety import check_safety
from backend.app.verifier.breaker import CircuitBreaker
from backend.app.verifier.gemini import call_gemini_verifier, is_verifier_gate_open

DiagnosisOutcome = Literal[
    "correct",
    "correct_with_conflicting_reasoning",
    "evidence_supported_finding",
    "tentative_pattern",
    "negated_only",
    "ambiguous",
    "inconclusive",
    "language_not_analysed",
    "safety_stop",
    "not_provided",
]

ConfidenceLabel = Literal[
    "not_applicable",
    "low_tentative",
    "rule_matched_exact",
    "multi_cue_rule_matched",
    "ai_verified_grounded",
]

_AMBIGUOUS_RE = re.compile(
    r"\b(?:guess(?:ed|ing)?|idk|don['’‘]t know|not sure|unsure|maybe|random(?:ly)?|"
    r"just thought|no idea|forgot|feeling)\b",
    re.IGNORECASE,
)

_CORRECT_REASONING_RE = re.compile(
    r"\b(?:equal parts?|same whole|common denominator|equivalent|multiply(?:ing)? both|"
    r"divide(?:d)? both|distance from zero|number line|"
    r"mov(?:e|ed|ing)\s+\d+\s+(?:steps?|units?)\s+(?:to the\s+)?(?:right|left)|"
    r"like terms?|both sides|add exponents?|per hundred|out of 100|"
    r"sum of (?:angles|sides)|length\s*[×x*]\s*width)\b",
    re.IGNORECASE,
)


@dataclass
class EvidenceMatch:
    misconception_code: str
    misconception_name: str
    student_message: str
    source: Literal["rule", "verifier"]
    quote: str
    span_start: int
    span_end: int
    strength: Literal["choice_and_explanation", "explanation_only"]
    suspected_gap_code: str
    recommended_exercise_code: str | None
    recommended_visual_key: str | None


@dataclass
class MultiDiagnosisOutput:
    question_code: str
    selected_option_key: str | None
    submitted_value: str | None
    correct_answer_label: str
    correct_option_key: str | None
    is_correct: bool | None
    outcome: DiagnosisOutcome
    confidence_label: ConfidenceLabel
    is_partially_correct: bool
    explanation_status: Literal["not_provided", "analysed", "not_analysed_language", "safety_stop"]
    redacted_text: str | None
    redaction_categories: list[str] = field(default_factory=list)
    highlights: list[dict[str, Any]] = field(default_factory=list)
    findings: list[EvidenceMatch] = field(default_factory=list)
    pattern_checks: list[dict[str, str]] = field(default_factory=list)
    not_confirmed: list[dict[str, str]] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    trace_status: Literal["reviewed_path", "no_reviewed_path", "not_needed"] = "no_reviewed_path"
    trace_message: str = "No reviewed prerequisite path is available yet."
    trace_steps: list[dict[str, str]] = field(default_factory=list)
    recommended_concept_code: str | None = None
    recommended_exercise_code: str | None = None
    recommended_visual_key: str | None = None
    summary_message: str = ""
    safety_message: str | None = None
    mode: Literal["rules_only", "rules_plus_verifier"] = "rules_only"


def _normalize_numeric(raw: str) -> str:
    return raw.strip().replace(" ", "").lower().lstrip("+")


def evaluate_numeric_answer(check_expr: str, submitted: str) -> bool:
    """Safely evaluate numeric/fraction/text answer expressions without eval()."""
    parts = check_expr.strip().split(maxsplit=1)
    kind = parts[0]
    if kind == "equals" and len(parts) == 2:
        target = parts[1].strip()
        try:
            if "/" in target or "/" in submitted:
                return Fraction(submitted.strip()) == Fraction(target)
            return abs(float(submitted.strip()) - float(target)) < 1e-9
        except (ValueError, ZeroDivisionError):
            return False
    if kind == "text" and len(parts) == 2:
        return _normalize_numeric(submitted) == _normalize_numeric(parts[1])
    return False


def _compute_db_trace(
    db: Session, suspected_gap_code: str, observed_concept_code: str
) -> tuple[Literal["reviewed_path", "no_reviewed_path", "not_needed"], str, list[dict[str, str]]]:
    """Approved-edges-only BFS over persisted concept_edges."""
    if suspected_gap_code == observed_concept_code:
        return (
            "not_needed",
            "This idea is itself the starting point; no prerequisite trace is needed.",
            [],
        )

    concepts = {c.id: c for c in db.scalars(select(Concept)).all()}
    by_code = {c.code: c for c in concepts.values()}
    start = by_code.get(suspected_gap_code)
    goal = by_code.get(observed_concept_code)
    if start is None or goal is None:
        return ("no_reviewed_path", "No reviewed prerequisite path is available yet.", [])

    edges = db.scalars(select(ConceptEdge).where(ConceptEdge.status == "approved")).all()
    adj: dict[str, list[str]] = {}
    for edge in edges:
        src = concepts.get(edge.from_concept_id)
        dst = concepts.get(edge.to_concept_id)
        if src and dst:
            adj.setdefault(src.code, []).append(dst.code)
    for vals in adj.values():
        vals.sort()

    queue: deque[list[str]] = deque([[suspected_gap_code]])
    visited: set[str] = {suspected_gap_code}
    while queue:
        path = queue.popleft()
        cur = path[-1]
        for nxt in adj.get(cur, []):
            if nxt in visited:
                continue
            new_path = [*path, nxt]
            if nxt == observed_concept_code:
                steps = [
                    {"concept_id": code, "name": by_code[code].name}
                    for code in new_path
                    if code in by_code
                ]
                return ("reviewed_path", "Reviewed prerequisite path found.", steps)
            visited.add(nxt)
            queue.append(new_path)
    return ("no_reviewed_path", "No reviewed prerequisite path is available yet.", [])


def diagnose_catalog_question(
    *,
    db: Session,
    bundle: ContentBundle,
    question: Question,
    selected_option_key: str | None,
    submitted_value: str | None,
    explanation: str | None,
    reasoning_option_id: str | None,
    settings: Settings | None = None,
    breaker: CircuitBreaker | None = None,
    privacy_doc_path: Path | None = None,
    verifier_transport: httpx.BaseTransport | None = None,
) -> MultiDiagnosisOutput:
    """Modular, evidence-first diagnosis engine supporting all Classes 5-8 topics."""
    opts_by_key = {o.option_key: o for o in question.options}
    correct_opt = next((o for o in question.options if o.is_correct), None)
    correct_answer_label = (
        correct_opt.label
        if correct_opt is not None
        else question.check_expr.removeprefix("equals ").removeprefix("text ").strip()
    )
    correct_option_key = correct_opt.option_key if correct_opt else None

    is_correct = False
    selected_maps_to: str | None = None
    if question.question_type == "mcq" and selected_option_key is not None:
        chosen = opts_by_key.get(selected_option_key)
        if chosen is not None:
            is_correct = chosen.is_correct
            selected_maps_to = chosen.misconception_code
    elif submitted_value is not None and submitted_value.strip():
        is_correct = evaluate_numeric_answer(question.check_expr, submitted_value)

    reasoning_maps_to: str | None = None
    if reasoning_option_id:
        for ro in question.reasoning_options_json:
            if ro.get("id") == reasoning_option_id:
                maps_to = ro.get("maps_to")
                if isinstance(maps_to, str) and maps_to:
                    reasoning_maps_to = maps_to
                break

    candidate_codes = sorted(
        {
            *(o.misconception_code for o in question.options if o.misconception_code),
            *(
                str(ro["maps_to"])
                for ro in question.reasoning_options_json
                if isinstance(ro.get("maps_to"), str) and ro.get("maps_to")
            ),
        }
    )

    # Load option/reasoning candidates AND same-topic misconception patterns so
    # explicit explanation evidence (e.g., "ignored the negative sign" on INT-6-01)
    # is scanned even when attached to another question in the same topic.
    # Choice-only pattern_checks below remain strictly scoped to selected_maps_to /
    # reasoning_maps_to.
    option_patterns = (
        db.scalars(
            select(MisconceptionPattern).where(MisconceptionPattern.code.in_(candidate_codes))
        ).all()
        if candidate_codes
        else []
    )
    topic_patterns = db.scalars(
        select(MisconceptionPattern).where(MisconceptionPattern.topic_id == question.topic_id)
    ).all()
    patterns_by_code = {p.code: p for p in option_patterns}
    scan_patterns_by_code = {**patterns_by_code, **{p.code: p for p in topic_patterns}}

    raw_text = explanation.strip() if explanation is not None else ""
    notices: list[str] = []

    if not raw_text:
        pattern_checks: list[dict[str, str]] = []
        if selected_maps_to and selected_maps_to in patterns_by_code:
            p = patterns_by_code[selected_maps_to]
            pattern_checks.append(
                {
                    "misconception_id": p.code,
                    "name": p.name,
                    "message": (
                        "Your answer matches a common idea. Explain your thinking to check it."
                    ),
                }
            )
        elif reasoning_maps_to and reasoning_maps_to in patterns_by_code:
            p = patterns_by_code[reasoning_maps_to]
            pattern_checks.append(
                {
                    "misconception_id": p.code,
                    "name": p.name,
                    "message": (
                        "Your reasoning choice matches a common idea. "
                        "Write your own explanation to check it."
                    ),
                }
            )

        if is_correct:
            outcome: DiagnosisOutcome = "tentative_pattern" if pattern_checks else "correct"
            conf: ConfidenceLabel = "low_tentative" if pattern_checks else "not_applicable"
            summary = (
                "Your answer is correct, though your selected reasoning suggests "
                "a possible pattern to double-check."
                if pattern_checks
                else (
                    "Your answer is correct. Add a short explanation to review "
                    "your reasoning steps."
                )
            )
        else:
            notices.append("more_reasoning_needed")
            outcome = "tentative_pattern" if pattern_checks else "not_provided"
            conf = "low_tentative" if pattern_checks else "not_applicable"
            summary = (
                "Not quite. Your answer suggests a possible pattern, "
                "but we cannot confirm why without your explanation."
                if pattern_checks
                else (
                    "Not quite. RootTrace could not determine the reason "
                    "because no explanation was provided."
                )
            )
        return MultiDiagnosisOutput(
            question_code=question.code,
            selected_option_key=selected_option_key,
            submitted_value=submitted_value,
            correct_answer_label=correct_answer_label,
            correct_option_key=correct_option_key,
            is_correct=is_correct,
            outcome=outcome,
            confidence_label=conf,
            is_partially_correct=False,
            explanation_status="not_provided",
            redacted_text=None,
            pattern_checks=pattern_checks,
            notices=notices,
            recommended_visual_key=question.visual_model_key,
            summary_message=summary,
        )

    # Hard safety gate
    if check_safety(raw_text, bundle.safety_terms):
        return MultiDiagnosisOutput(
            question_code=question.code,
            selected_option_key=selected_option_key,
            submitted_value=submitted_value,
            correct_answer_label="",
            correct_option_key=None,
            is_correct=None,
            outcome="safety_stop",
            confidence_label="not_applicable",
            is_partially_correct=False,
            explanation_status="safety_stop",
            redacted_text=None,
            safety_message=bundle.safety_message,
            summary_message="Support message shown. No mathematical analysis was performed.",
        )

    # Language gate
    if has_devanagari(raw_text):
        notices.append("not_analysed_language")
        pcs: list[dict[str, str]] = []
        if selected_maps_to and selected_maps_to in patterns_by_code:
            p = patterns_by_code[selected_maps_to]
            pcs.append(
                {
                    "misconception_id": p.code,
                    "name": p.name,
                    "message": "Your answer matches a common idea. Explain in English to check it.",
                }
            )
        if not is_correct:
            notices.append("more_reasoning_needed")
        return MultiDiagnosisOutput(
            question_code=question.code,
            selected_option_key=selected_option_key,
            submitted_value=submitted_value,
            correct_answer_label=correct_answer_label,
            correct_option_key=correct_option_key,
            is_correct=is_correct,
            outcome="language_not_analysed",
            confidence_label="not_applicable",
            is_partially_correct=False,
            explanation_status="not_analysed_language",
            redacted_text=None,
            pattern_checks=pcs,
            notices=notices,
            recommended_visual_key=question.visual_model_key,
            summary_message="Written analysis currently supports English explanations only.",
        )

    # PII redaction before analysis
    redacted_text, redactions = redact(raw_text)
    if redactions:
        notices.append("personal_details_removed")

    clauses = split_clauses(redacted_text)
    findings_by_code: dict[str, list[EvidenceMatch]] = {}
    negated_codes: set[str] = set()
    highlights: list[dict[str, Any]] = []
    cue_match_count = 0

    for code in sorted(scan_patterns_by_code):
        pat = scan_patterns_by_code[code]
        for cue in pat.cue_patterns_json:
            scope = cue.get("scope")
            if isinstance(scope, list) and question.code not in scope:
                continue
            raw_pattern = cue.get("pattern")
            if not isinstance(raw_pattern, str) or not raw_pattern:
                continue
            expanded = raw_pattern
            # Support optional D01/D02 style numeric placeholders cleanly
            if "{wrong_den}" in expanded or "{right_den}" in expanded:
                wrong_opt = next(
                    (o for o in question.options if o.misconception_code == code), None
                )
                if wrong_opt and wrong_opt.value and "/" in wrong_opt.value:
                    expanded = expanded.replace(
                        "{wrong_den}", re.escape(wrong_opt.value.split("/")[1])
                    )
                if correct_opt and correct_opt.value and "/" in correct_opt.value:
                    expanded = expanded.replace(
                        "{right_den}", re.escape(correct_opt.value.split("/")[1])
                    )
            if "{wrong_num}" in expanded or "{right_num}" in expanded:
                wrong_opt = next(
                    (o for o in question.options if o.misconception_code == code), None
                )
                if wrong_opt and wrong_opt.value and "/" in wrong_opt.value:
                    expanded = expanded.replace(
                        "{wrong_num}", re.escape(wrong_opt.value.split("/")[0])
                    )
                if correct_opt and correct_opt.value and "/" in correct_opt.value:
                    expanded = expanded.replace(
                        "{right_num}", re.escape(correct_opt.value.split("/")[0])
                    )

            try:
                regex = re.compile(expanded, re.IGNORECASE)
            except re.error:
                continue

            for match in regex.finditer(redacted_text):
                start, end = match.span()
                if start >= end:
                    continue
                quote = redacted_text[start:end]
                if not quote:
                    continue
                clause_idx = next(
                    (i for i, cl in enumerate(clauses) if cl.start <= start < cl.end),
                    None,
                )
                if clause_idx is not None:
                    clause_text = clauses[clause_idx].text
                    # Guard GEO-M01: stating "Area is length x width" accurately in a contrast
                    # clause (without claiming perimeter uses length x width) is valid reasoning.
                    if (
                        code == "GEO-M01"
                        and re.search(r"\barea\b", clause_text, re.IGNORECASE)
                        and not re.search(r"\bperimeter\b", clause_text, re.IGNORECASE)
                    ):
                        continue
                    # Guard DAT-M01: counting pictograph stars and multiplying by the key is valid.
                    if code == "DAT-M01" and re.search(
                        r"\b(?:multipl(?:y|ied|ying)|times"
                        r"|each\s+star\s+(?:is|means|stands\s+for|represents)\s+[2-9])\b",
                        clause_text,
                        re.IGNORECASE,
                    ):
                        continue
                    # Guard INT-M02: "added 3 and 5" or "3+5=8" alone does NOT prove the
                    # "keep negative sign" misconception unless negative-sign retention or -8
                    # is also present (e.g., "added 3 and 5, then subtracted 6" is NOT INT-M02).
                    if code == "INT-M02" and cue.get("id") in {"INT-M02-C1", "INT-M02-C3"}:
                        mentions_keep_neg = bool(
                            re.search(
                                r"\b(?:keep|kept|keeping|stay|put)\b.{0,24}\b(?:minus|negative)\b|"
                                r"-\s*8\b",
                                redacted_text,
                                re.IGNORECASE,
                            )
                        )
                        if not mentions_keep_neg:
                            continue
                    if is_span_negated(redacted_text, clauses, clause_idx, start, end):
                        negated_codes.add(code)
                        continue
                cue_match_count += 1
                strength: Literal["choice_and_explanation", "explanation_only"] = (
                    "choice_and_explanation" if selected_maps_to == code else "explanation_only"
                )
                em = EvidenceMatch(
                    misconception_code=code,
                    misconception_name=pat.name,
                    student_message=pat.student_message,
                    source="rule",
                    quote=quote,
                    span_start=start,
                    span_end=end,
                    strength=strength,
                    suspected_gap_code=pat.suspected_gap_code,
                    recommended_exercise_code=pat.recommended_exercise_code,
                    recommended_visual_key=pat.recommended_visual_key or question.visual_model_key,
                )
                findings_by_code.setdefault(code, []).append(em)
                highlights.append(
                    {"start": start, "end": end, "misconception_id": code, "source": "rule"}
                )

    verifier_ungrounded: set[str] = set()
    verifier_not_found: set[str] = set()
    mode: Literal["rules_only", "rules_plus_verifier"] = "rules_only"
    used_verifier_finding = False

    remaining = [
        c for c in sorted(patterns_by_code) if c not in findings_by_code and c not in negated_codes
    ]
    if settings is not None and settings.llm_enabled and remaining:
        if is_verifier_gate_open(settings, bundle, raw_text, privacy_doc_path):
            active_breaker = breaker or CircuitBreaker()
            pairs = [(c, patterns_by_code[c].statement) for c in remaining]
            resp = call_gemini_verifier(
                settings=settings,
                breaker=active_breaker,
                system_prompt=bundle.verifier_prompt,
                redacted_text=redacted_text,
                candidates=pairs,
                transport=verifier_transport,
            )
            if resp is None:
                notices.append("llm_unavailable")
            else:
                mode = "rules_plus_verifier"
                by_id = {r.id: r for r in resp.results}
                for code in remaining:
                    vr = by_id.get(code)
                    if vr is None or not vr.present or not vr.evidence:
                        verifier_not_found.add(code)
                        continue
                    grounded = ground_verifier_span(redacted_text, vr.evidence)
                    if grounded is None:
                        verifier_ungrounded.add(code)
                        continue
                    start, end, matched_text = grounded
                    clause_idx = next(
                        (i for i, cl in enumerate(clauses) if cl.start <= start < cl.end),
                        None,
                    )
                    if clause_idx is not None and is_span_negated(
                        redacted_text, clauses, clause_idx, start, end
                    ):
                        negated_codes.add(code)
                        continue
                    pat = patterns_by_code[code]
                    strength = (
                        "choice_and_explanation" if selected_maps_to == code else "explanation_only"
                    )
                    findings_by_code.setdefault(code, []).append(
                        EvidenceMatch(
                            misconception_code=code,
                            misconception_name=pat.name,
                            student_message=pat.student_message,
                            source="verifier",
                            quote=matched_text,
                            span_start=start,
                            span_end=end,
                            strength=strength,
                            suspected_gap_code=pat.suspected_gap_code,
                            recommended_exercise_code=pat.recommended_exercise_code,
                            recommended_visual_key=pat.recommended_visual_key
                            or question.visual_model_key,
                        )
                    )
                    highlights.append(
                        {"start": start, "end": end, "misconception_id": code, "source": "verifier"}
                    )
                    used_verifier_finding = True
        else:
            notices.append("llm_skipped")

    findings: list[EvidenceMatch] = []
    for code in sorted(findings_by_code):
        matches = sorted(
            findings_by_code[code], key=lambda m: (m.span_start, -(m.span_end - m.span_start))
        )
        findings.append(matches[0])

    not_confirmed: list[dict[str, str]] = []
    for code in sorted(scan_patterns_by_code):
        if code in findings_by_code:
            continue
        if code in negated_codes:
            not_confirmed.append({"misconception_id": code, "reason": "negated"})
        elif code in verifier_ungrounded:
            not_confirmed.append({"misconception_id": code, "reason": "ungrounded"})
        elif code in verifier_not_found:
            not_confirmed.append({"misconception_id": code, "reason": "not_found_by_verifier"})

    pattern_checks_out: list[dict[str, str]] = []
    if not findings:
        if (
            selected_maps_to
            and selected_maps_to in patterns_by_code
            and selected_maps_to not in negated_codes
        ):
            p = patterns_by_code[selected_maps_to]
            pattern_checks_out.append(
                {
                    "misconception_id": p.code,
                    "name": p.name,
                    "message": (
                        "Your answer matches a common idea. Explain your thinking to check it."
                    ),
                }
            )
        elif (
            reasoning_maps_to
            and reasoning_maps_to in patterns_by_code
            and reasoning_maps_to not in negated_codes
        ):
            p = patterns_by_code[reasoning_maps_to]
            pattern_checks_out.append(
                {
                    "misconception_id": p.code,
                    "name": p.name,
                    "message": (
                        "Your reasoning choice matches a common idea. "
                        "Write your own explanation to check it."
                    ),
                }
            )

    has_correct_cue = _CORRECT_REASONING_RE.search(redacted_text) is not None
    is_ambiguous = _AMBIGUOUS_RE.search(redacted_text) is not None or len(redacted_text.split()) < 3
    is_partially_correct = bool(
        (has_correct_cue and (not is_correct or findings)) or (is_correct and findings)
    )

    if is_correct and findings:
        notices.append("explanation_conflicts_with_answer")
        outcome = "correct_with_conflicting_reasoning"
        conf = "multi_cue_rule_matched" if cue_match_count > 1 else "rule_matched_exact"
        summary = (
            "Your answer is correct, but your explanation contains words "
            "matching a possible misconception."
        )
    elif findings:
        outcome = "evidence_supported_finding"
        if used_verifier_finding and cue_match_count == 0:
            conf = "ai_verified_grounded"
        elif cue_match_count > 1 or len(findings) > 1:
            conf = "multi_cue_rule_matched"
        else:
            conf = "rule_matched_exact"
        summary = (
            f"RootTrace found {len(findings)} explanation-supported pattern(s) with exact quotes."
        )
    elif is_correct:
        outcome = "correct"
        conf = "not_applicable"
        if has_correct_cue:
            summary = (
                "Your answer is correct, and no misconception cues were confirmed "
                "in your explanation."
            )
        else:
            notices.append("reasoning_not_validated")
            summary = (
                "Your answer is correct, though RootTrace could not verify that your written "
                "reasoning supports it. Compare your steps with the expected reasoning below."
            )
    elif negated_codes:
        notices.append("more_reasoning_needed")
        outcome = "negated_only"
        conf = "not_applicable"
        summary = (
            "Not quite. Your explanation explicitly ruled out a common misconception pattern, "
            "so RootTrace could not determine the exact reason for the answer."
        )
    elif is_ambiguous:
        notices.append("more_reasoning_needed")
        notices.append("ambiguous_explanation")
        outcome = "ambiguous"
        conf = "low_tentative"
        summary = (
            "Not quite. Your explanation was too brief or uncertain "
            "to determine the underlying idea. Try describing one step you used."
        )
    else:
        notices.append("more_reasoning_needed")
        outcome = "inconclusive"
        conf = "low_tentative"
        summary = (
            "Not quite. RootTrace could not determine the reason from this explanation alone. "
            "Try checking the visual model or step-by-step hint."
        )

    trace_status: Literal["reviewed_path", "no_reviewed_path", "not_needed"] = "no_reviewed_path"
    trace_msg = "No reviewed prerequisite path is available yet."
    trace_steps: list[dict[str, str]] = []
    rec_concept: str | None = None
    rec_exercise: str | None = None
    rec_visual: str | None = question.visual_model_key

    if findings:
        primary = findings[0]
        primary_pat = scan_patterns_by_code.get(primary.misconception_code)
        rec_concept = primary.suspected_gap_code
        rec_exercise = primary.recommended_exercise_code
        rec_visual = primary.recommended_visual_key or question.visual_model_key
        if primary_pat is not None:
            trace_status, trace_msg, trace_steps = _compute_db_trace(
                db, primary_pat.suspected_gap_code, primary_pat.observed_concept_code
            )

    highlights.sort(key=lambda h: (int(h["start"]), int(h["end"])))
    return MultiDiagnosisOutput(
        question_code=question.code,
        selected_option_key=selected_option_key,
        submitted_value=submitted_value,
        correct_answer_label=correct_answer_label,
        correct_option_key=correct_option_key,
        is_correct=is_correct,
        outcome=outcome,
        confidence_label=conf,
        is_partially_correct=is_partially_correct,
        explanation_status="analysed",
        redacted_text=redacted_text,
        redaction_categories=redactions,
        highlights=highlights,
        findings=findings,
        pattern_checks=pattern_checks_out,
        not_confirmed=not_confirmed,
        notices=notices,
        trace_status=trace_status,
        trace_message=trace_msg,
        trace_steps=trace_steps,
        recommended_concept_code=rec_concept,
        recommended_exercise_code=rec_exercise,
        recommended_visual_key=rec_visual,
        summary_message=summary,
        mode=mode,
    )
