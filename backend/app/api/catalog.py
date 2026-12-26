from __future__ import annotations

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.auth.deps import get_optional_user, require_roles
from backend.app.content.loader import ContentBundle
from backend.app.db.models import (
    AchievementRecord,
    Assignment,
    ClassMembership,
    Concept,
    ConceptEdge,
    DiagnosisResult,
    EvidenceRecord,
    ExerciseAttempt,
    LearningProgress,
    MathTopic,
    MisconceptionPattern,
    PracticeExercise,
    Question,
    StudentAttempt,
    StudentExplanation,
    User,
)
from backend.app.db.session import get_db
from backend.app.engine.multi_diagnosis import diagnose_catalog_question, evaluate_numeric_answer
from backend.app.errors import ApiError
from backend.app.ratelimit import DatabaseRateLimiter

router = APIRouter(prefix="/catalog", tags=["catalog"])


class AttemptIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_option_key: str | None = Field(default=None, max_length=8)
    submitted_value: str | None = Field(default=None, max_length=80)
    explanation: str | None = Field(default=None, max_length=500)
    reasoning_option_id: str | None = Field(default=None, max_length=48)
    input_mode: Literal["none", "option", "text", "voice_transcript"] = "text"
    assignment_id: int | None = None


class ExerciseSubmitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_key: str = Field(min_length=1, max_length=8)
    attempt: Literal[1, 2]
    diagnosis_result_id: int | None = None


class EdgeReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rationale: str | None = Field(default=None, max_length=500)
    action: Literal["comment_only", "approve", "reject"] = "comment_only"
    reviewer_name: str = Field(default="", max_length=120)


def _award_badges(db: Session, student_id: int) -> list[dict[str, str]]:
    newly_earned: list[dict[str, str]] = []
    existing = {
        a.badge_code
        for a in db.scalars(
            select(AchievementRecord).where(AchievementRecord.student_id == student_id)
        ).all()
    }
    total_attempts = len(
        db.scalars(select(StudentAttempt.id).where(StudentAttempt.student_id == student_id)).all()
    )
    expl_count = len(
        db.scalars(
            select(StudentExplanation.id)
            .join(StudentAttempt, StudentAttempt.id == StudentExplanation.attempt_id)
            .where(
                StudentAttempt.student_id == student_id,
                StudentExplanation.input_mode.in_(["text", "voice_transcript"]),
                StudentExplanation.redacted_text.is_not(None),
            )
        ).all()
    )
    ex_done = int(
        db.scalar(
            select(func.count(func.distinct(ExerciseAttempt.exercise_id))).where(
                ExerciseAttempt.student_id == student_id, ExerciseAttempt.is_correct.is_(True)
            )
        )
        or 0
    )

    candidates = [
        (
            "first_attempt",
            total_attempts >= 1,
            "First Step",
            "Completed your first question attempt.",
        ),
        ("five_attempts", total_attempts >= 5, "Steady Explorer", "Completed 5 practice attempts."),
        (
            "first_explanation",
            expl_count >= 1,
            "Thinking Explained",
            "Shared written reasoning for feedback.",
        ),
        (
            "five_explanations",
            expl_count >= 5,
            "Deep Reflector",
            "Explained your thinking 5 times.",
        ),
        (
            "first_exercise",
            ex_done >= 1,
            "Practice Builder",
            "Completed a targeted practice exercise.",
        ),
    ]
    for code, cond, title, desc in candidates:
        if cond and code not in existing:
            db.add(
                AchievementRecord(
                    student_id=student_id, badge_code=code, title=title, description=desc
                )
            )
            newly_earned.append({"badge_code": code, "title": title, "description": desc})
    return newly_earned


@router.get("/topics")
async def list_topics(
    grade: int | None = Query(default=None, ge=5, le=8),
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    stmt = select(MathTopic).order_by(MathTopic.grade_level, MathTopic.display_order)
    if grade is not None:
        stmt = stmt.where(MathTopic.grade_level == grade)
    topics = db.scalars(stmt).all()
    questions = db.scalars(select(Question)).all()
    counts: dict[int, int] = {}
    for q in questions:
        counts[q.topic_id] = counts.get(q.topic_id, 0) + 1
    return [
        {
            "id": t.id,
            "slug": t.slug,
            "title": t.title,
            "grade_level": t.grade_level,
            "description": t.description,
            "curriculum_status": t.curriculum_status,
            "visual_model_key": t.visual_model_key,
            "question_count": counts.get(t.id, 0),
        }
        for t in topics
    ]


@router.get("/questions")
async def list_questions(
    grade: int | None = Query(default=None, ge=5, le=8),
    topic: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    stmt = select(Question).order_by(Question.grade_level, Question.code)
    if grade is not None:
        stmt = stmt.where(Question.grade_level == grade)
    if difficulty in {"easy", "medium", "hard"}:
        stmt = stmt.where(Question.difficulty == difficulty)
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}
    if topic:
        t_obj = next((t for t in topics_by_id.values() if t.slug == topic), None)
        if t_obj is None:
            return []
        stmt = stmt.where(Question.topic_id == t_obj.id)
    questions = db.scalars(stmt).all()
    return [
        {
            "code": q.code,
            "stem": q.stem,
            "grade_level": q.grade_level,
            "topic_slug": topics_by_id[q.topic_id].slug if q.topic_id in topics_by_id else "",
            "topic_title": topics_by_id[q.topic_id].title if q.topic_id in topics_by_id else "",
            "difficulty": q.difficulty,
            "question_type": q.question_type,
            "visual_model_key": q.visual_model_key,
            "status": q.status,
            "source": q.source,
        }
        for q in questions
    ]


@router.get("/questions/{code}")
async def get_question(code: str, db: Session = Depends(get_db)) -> dict[str, Any]:  # noqa: B008
    q = db.scalar(select(Question).where(Question.code == code))
    if q is None:
        raise ApiError(404, "not_found", f"Question not found: {code}")
    topic = db.get(MathTopic, q.topic_id)
    concept = db.get(Concept, q.concept_id) if q.concept_id else None
    return {
        "code": q.code,
        "stem": q.stem,
        "grade_level": q.grade_level,
        "topic_slug": topic.slug if topic else "",
        "topic_title": topic.title if topic else "",
        "concept_code": concept.code if concept else None,
        "concept_name": concept.name if concept else None,
        "difficulty": q.difficulty,
        "question_type": q.question_type,
        "hint": q.hint,
        "visual_model_key": q.visual_model_key,
        "visual_config": q.visual_config_json,
        "status": q.status,
        "source": q.source,
        "options": [
            {
                "key": o.option_key,
                "label": o.label,
                "visual_config": o.visual_config_json,
            }
            for o in q.options
        ],
        "reasoning_options": [
            {"id": ro["id"], "label": ro["label"]}
            for ro in q.reasoning_options_json
            if "id" in ro and "label" in ro
        ],
        "related_question_codes": q.related_question_codes_json,
    }


@router.get("/questions/{code}/latest-attempt")
async def get_latest_attempt(
    code: str,
    db: Session = Depends(get_db),  # noqa: B008
    user: User = Depends(require_roles("student")),  # noqa: B008
) -> dict[str, Any] | None:
    """Return the signed-in student's latest saved attempt for a question (never safety text)."""
    q = db.scalar(select(Question).where(Question.code == code))
    if q is None:
        raise ApiError(404, "not_found", f"Question not found: {code}")
    attempt = db.scalar(
        select(StudentAttempt)
        .where(
            StudentAttempt.student_id == user.id,
            StudentAttempt.question_id == q.id,
        )
        .order_by(StudentAttempt.created_at.desc(), StudentAttempt.id.desc())
        .limit(1)
    )
    if attempt is None:
        return None
    if attempt.diagnosis_outcome == "safety_stop":
        return {
            "attempt_id": attempt.id,
            "diagnosis_result_id": None,
            "question_code": q.code,
            "selected_option_key": None,
            "is_correct": None,
            "outcome": "safety_stop",
            "confidence_label": "not_applicable",
            "explanation": {"status": "safety_stop", "text": None, "redactions": []},
            "findings": [],
            "pattern_checks": [],
            "solution_explanation": None,
            "expected_reasoning": None,
            "summary_message": "Support message shown. No mathematical analysis was performed.",
            "created_at": attempt.created_at.isoformat(),
        }
    expl = db.scalar(select(StudentExplanation).where(StudentExplanation.attempt_id == attempt.id))
    diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == attempt.id))
    ev_rows = (
        db.scalars(
            select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
        ).all()
        if diag
        else []
    )
    pats_by_code = (
        {
            p.code: p
            for p in db.scalars(
                select(MisconceptionPattern).where(
                    MisconceptionPattern.code.in_([e.misconception_code for e in ev_rows])
                )
            ).all()
        }
        if ev_rows
        else {}
    )
    correct_opt = next((o for o in q.options if o.is_correct), None)
    return {
        "attempt_id": attempt.id,
        "diagnosis_result_id": diag.id if diag else None,
        "question_code": q.code,
        "selected_option_key": attempt.selected_option_key,
        "correct_answer_label": correct_opt.label if correct_opt else "",
        "is_correct": attempt.is_correct,
        "outcome": attempt.diagnosis_outcome,
        "confidence_label": attempt.confidence_label,
        "explanation": {
            "status": expl.language_status if expl else "not_provided",
            "text": expl.redacted_text if expl else None,
            "redactions": expl.redaction_categories_json if expl else [],
        },
        "findings": [
            {
                "misconception_code": e.misconception_code,
                "name": pats_by_code[e.misconception_code].name
                if e.misconception_code in pats_by_code
                else e.misconception_code,
                "quote": e.quote,
                "source": e.source,
                "strength": e.strength,
            }
            for e in ev_rows
        ],
        "pattern_checks": diag.pattern_checks_json if diag else [],
        "solution_explanation": q.solution_explanation,
        "expected_reasoning": q.expected_reasoning,
        "summary_message": diag.summary_message if diag else "",
        "created_at": attempt.created_at.isoformat(),
    }


@router.post("/questions/{code}/attempt")
async def submit_question_attempt(
    request: Request,
    code: str,
    body: AttemptIn,
    db: Session = Depends(get_db),  # noqa: B008
    user: User | None = Depends(get_optional_user),  # noqa: B008
) -> dict[str, Any]:
    limiter: DatabaseRateLimiter = request.app.state.diagnosis_limiter
    client_ip = request.client.host if request.client else "unknown"
    rl_key = f"diag:user:{user.id}" if user is not None else f"diag:ip:{client_ip}"
    if not limiter.allow(rl_key):
        raise ApiError(429, "rate_limited", "Too many requests. Please wait a moment.")

    q = db.scalar(select(Question).where(Question.code == code))
    if q is None:
        raise ApiError(404, "not_found", f"Question not found: {code}")
    if q.question_type == "mcq" and not body.selected_option_key:
        raise ApiError(422, "validation_failed", "An answer option is required for MCQ questions.")
    if q.question_type == "numeric" and not (body.submitted_value and body.submitted_value.strip()):
        raise ApiError(422, "validation_failed", "A numeric answer is required.")
    if body.selected_option_key and not any(
        o.option_key == body.selected_option_key for o in q.options
    ):
        raise ApiError(422, "validation_failed", "Unknown option key for this question.")
    if body.reasoning_option_id and not any(
        ro.get("id") == body.reasoning_option_id for ro in q.reasoning_options_json
    ):
        raise ApiError(422, "validation_failed", "Unknown reasoning option for this question.")

    if body.assignment_id is not None:
        asg = db.get(Assignment, body.assignment_id)
        if asg is None:
            raise ApiError(404, "not_found", "Assignment not found.")
        if user is None or user.role != "student":
            raise ApiError(403, "forbidden", "Student authentication required for assignments.")
        enrolled = db.scalar(
            select(ClassMembership.id).where(
                ClassMembership.class_id == asg.class_id,
                ClassMembership.student_id == user.id,
                ClassMembership.status == "active",
            )
        )
        if enrolled is None:
            raise ApiError(403, "forbidden", "You are not enrolled in this assignment's class.")

    bundle: ContentBundle = request.app.state.content
    res = diagnose_catalog_question(
        db=db,
        bundle=bundle,
        question=q,
        selected_option_key=body.selected_option_key,
        submitted_value=body.submitted_value,
        explanation=body.explanation,
        reasoning_option_id=body.reasoning_option_id,
        settings=request.app.state.settings,
        breaker=request.app.state.verifier_breaker,
        privacy_doc_path=request.app.state.settings.reviews_dir.parent / "PRIVACY.md",
    )

    diagnosis_id: int | None = None
    badges_earned: list[dict[str, str]] = []
    if user is not None and user.role == "student":
        attempt = StudentAttempt(
            student_id=user.id,
            question_id=q.id,
            assignment_id=body.assignment_id,
            selected_option_key=body.selected_option_key,
            submitted_value=body.submitted_value,
            is_correct=res.is_correct,
            diagnosis_outcome=res.outcome,
            confidence_label=res.confidence_label,
        )
        db.add(attempt)
        db.flush()

        stored_mode = body.input_mode
        if res.explanation_status == "not_provided":
            stored_mode = "option" if body.reasoning_option_id else "none"

        db.add(
            StudentExplanation(
                attempt_id=attempt.id,
                input_mode=stored_mode,
                reasoning_option_id=body.reasoning_option_id,
                redacted_text=None
                if res.explanation_status == "safety_stop"
                else res.redacted_text,
                redaction_categories_json=res.redaction_categories,
                language_status=res.explanation_status,
            )
        )
        diag = DiagnosisResult(
            attempt_id=attempt.id,
            mode=res.mode,
            possible_misconception_code=res.findings[0].misconception_code
            if res.findings
            else None,
            suspected_gap_code=res.findings[0].suspected_gap_code if res.findings else None,
            recommended_concept_code=res.recommended_concept_code,
            recommended_exercise_code=res.recommended_exercise_code,
            recommended_visual_key=res.recommended_visual_key,
            trace_status=res.trace_status,
            trace_steps_json=res.trace_steps,
            pattern_checks_json=res.pattern_checks,
            not_confirmed_json=res.not_confirmed,
            notices_json=res.notices,
            summary_message=res.summary_message,
            is_partially_correct=res.is_partially_correct,
        )
        db.add(diag)
        db.flush()
        diagnosis_id = diag.id
        for f in res.findings:
            db.add(
                EvidenceRecord(
                    diagnosis_result_id=diag.id,
                    misconception_code=f.misconception_code,
                    source=f.source,
                    quote=f.quote,
                    span_start=f.span_start,
                    span_end=f.span_end,
                    strength=f.strength,
                    is_negated=False,
                )
            )
        lp = db.scalar(
            select(LearningProgress).where(
                LearningProgress.student_id == user.id, LearningProgress.topic_id == q.topic_id
            )
        )
        if lp is None:
            lp = LearningProgress(
                student_id=user.id,
                topic_id=q.topic_id,
                questions_attempted=0,
                questions_correct=0,
                exercises_completed=0,
                evidence_findings_count=0,
            )
            db.add(lp)
        lp.questions_attempted += 1
        if res.is_correct:
            lp.questions_correct += 1
        if res.findings:
            lp.evidence_findings_count += len(res.findings)
        lp.last_question_code = q.code
        lp.last_attempt_at = attempt.created_at
        badges_earned = _award_badges(db, user.id)
        db.commit()

    return {
        "persisted": diagnosis_id is not None,
        "diagnosis_result_id": diagnosis_id,
        "question_code": res.question_code,
        "selected_option_key": res.selected_option_key,
        "correct_option_key": res.correct_option_key,
        "correct_answer_label": res.correct_answer_label,
        "is_correct": res.is_correct,
        "outcome": res.outcome,
        "confidence_label": res.confidence_label,
        "is_partially_correct": res.is_partially_correct,
        "explanation": {
            "status": res.explanation_status,
            "text": res.redacted_text,
            "redactions": res.redaction_categories,
            "highlights": res.highlights,
        },
        "findings": [
            {
                "misconception_code": f.misconception_code,
                "name": f.misconception_name,
                "student_message": f.student_message,
                "source": f.source,
                "quote": f.quote,
                "span": {"start": f.span_start, "end": f.span_end},
                "strength": f.strength,
                "suspected_gap_code": f.suspected_gap_code,
                "recommended_exercise_code": f.recommended_exercise_code,
                "recommended_visual_key": f.recommended_visual_key,
            }
            for f in res.findings
        ],
        "pattern_checks": res.pattern_checks,
        "not_confirmed": res.not_confirmed,
        "notices": res.notices,
        "trace": {
            "status": res.trace_status,
            "message": res.trace_message,
            "steps": res.trace_steps,
        },
        "recommended_concept_code": res.recommended_concept_code,
        "recommended_exercise_code": res.recommended_exercise_code,
        "recommended_visual_key": res.recommended_visual_key,
        "solution_explanation": None
        if res.explanation_status == "safety_stop"
        else q.solution_explanation,
        "expected_reasoning": None
        if res.explanation_status == "safety_stop"
        else q.expected_reasoning,
        "summary_message": res.summary_message,
        "safety_message": res.safety_message,
        "mode": res.mode,
        "badges_earned": badges_earned,
    }


@router.get("/exercises/{code}")
async def get_catalog_exercise(code: str, db: Session = Depends(get_db)) -> dict[str, Any]:  # noqa: B008
    ex = db.scalar(select(PracticeExercise).where(PracticeExercise.code == code))
    if ex is None:
        raise ApiError(404, "not_found", f"Exercise not found: {code}")
    return {
        "code": ex.code,
        "title": ex.title,
        "prompt": ex.prompt,
        "visual_model_key": ex.visual_model_key,
        "visual_config": ex.visual_config_json,
        "options": [
            {"id": o["id"], "label": o["label"], "visual": o.get("visual")} for o in ex.options_json
        ],
        "status": ex.status,
    }


@router.post("/exercises/{code}/attempt")
async def submit_catalog_exercise(
    request: Request,
    code: str,
    body: ExerciseSubmitIn,
    db: Session = Depends(get_db),  # noqa: B008
    user: User | None = Depends(get_optional_user),  # noqa: B008
) -> dict[str, Any]:
    limiter: DatabaseRateLimiter = request.app.state.exercise_limiter
    client_ip = request.client.host if request.client else "unknown"
    rl_key = f"ex:user:{user.id}" if user is not None else f"ex:ip:{client_ip}"
    if not limiter.allow(rl_key):
        raise ApiError(429, "rate_limited", "Too many exercise attempts. Please wait a moment.")

    ex = db.scalar(select(PracticeExercise).where(PracticeExercise.code == code))
    if ex is None:
        raise ApiError(404, "not_found", f"Exercise not found: {code}")
    chosen = next((o for o in ex.options_json if o.get("id") == body.option_key), None)
    if chosen is None:
        raise ApiError(422, "validation_failed", "Unknown option key for exercise.")

    if body.diagnosis_result_id is not None:
        diag = db.get(DiagnosisResult, body.diagnosis_result_id)
        if diag is None:
            raise ApiError(404, "not_found", "Diagnosis record not found.")
        linked_attempt = db.get(StudentAttempt, diag.attempt_id)
        if user is None or linked_attempt is None or linked_attempt.student_id != user.id:
            raise ApiError(403, "forbidden", "Cannot link another student's diagnosis record.")

    candidate_val = str(chosen.get("value") or chosen.get("text") or chosen.get("label") or "")
    is_correct = evaluate_numeric_answer(ex.check_expr, candidate_val)
    correct_opt = next(
        (
            o
            for o in ex.options_json
            if evaluate_numeric_answer(
                ex.check_expr, str(o.get("value") or o.get("text") or o.get("label") or "")
            )
        ),
        None,
    )

    if user is not None and user.role == "student":
        already_completed = (
            db.scalar(
                select(ExerciseAttempt.id).where(
                    ExerciseAttempt.student_id == user.id,
                    ExerciseAttempt.exercise_id == ex.id,
                    ExerciseAttempt.is_correct.is_(True),
                )
            )
            is not None
        )
        db.add(
            ExerciseAttempt(
                student_id=user.id,
                exercise_id=ex.id,
                diagnosis_result_id=body.diagnosis_result_id,
                attempt_number=body.attempt,
                selected_option_key=body.option_key,
                is_correct=is_correct,
                hint_shown=(not is_correct and body.attempt == 1),
            )
        )
        if is_correct and not already_completed:
            lp = db.scalar(
                select(LearningProgress).where(
                    LearningProgress.student_id == user.id, LearningProgress.topic_id == ex.topic_id
                )
            )
            if lp is None:
                lp = LearningProgress(
                    student_id=user.id,
                    topic_id=ex.topic_id,
                    questions_attempted=0,
                    questions_correct=0,
                    exercises_completed=0,
                    evidence_findings_count=0,
                )
                db.add(lp)
            lp.exercises_completed += 1
        _award_badges(db, user.id)
        db.commit()

    if is_correct:
        return {
            "correct": True,
            "explanation": ex.explanation,
            "hint": None,
            "correct_option_key": None,
        }
    if body.attempt == 1:
        return {"correct": False, "hint": ex.hint, "explanation": None, "correct_option_key": None}
    return {
        "correct": False,
        "hint": None,
        "explanation": ex.explanation,
        "correct_option_key": correct_opt["id"] if correct_opt else None,
    }


@router.get("/concepts")
async def get_concept_map(db: Session = Depends(get_db)) -> dict[str, Any]:  # noqa: B008
    topics = {t.id: t for t in db.scalars(select(MathTopic)).all()}
    concepts = db.scalars(select(Concept).order_by(Concept.grade_level, Concept.code)).all()
    concepts_by_id = {c.id: c for c in concepts}
    edges = db.scalars(select(ConceptEdge)).all()
    questions = db.scalars(select(Question)).all()
    q_by_concept: dict[int, list[str]] = {}
    for q in questions:
        if q.concept_id is not None:
            q_by_concept.setdefault(q.concept_id, []).append(q.code)

    return {
        "nodes": [
            {
                "id": c.id,
                "code": c.code,
                "name": c.name,
                "grade_level": c.grade_level,
                "topic_slug": topics[c.topic_id].slug if c.topic_id in topics else None,
                "visual_model_key": topics[c.topic_id].visual_model_key
                if c.topic_id in topics
                else "fractions",
                "status": c.status,
                "question_codes": q_by_concept.get(c.id, []),
            }
            for c in concepts
        ],
        "edges": [
            {
                "id": e.id,
                "from_code": concepts_by_id[e.from_concept_id].code,
                "to_code": concepts_by_id[e.to_concept_id].code,
                "rationale": e.rationale,
                "status": e.status,
                "reviewer_1": e.reviewer_1,
                "reviewer_2": e.reviewer_2,
                "reviewed_on": e.reviewed_on.isoformat() if e.reviewed_on else None,
            }
            for e in edges
            if e.from_concept_id in concepts_by_id and e.to_concept_id in concepts_by_id
        ],
    }


@router.post("/concepts/edges/{edge_id}/review")
async def review_concept_edge(
    edge_id: int,
    body: EdgeReviewIn,
    user: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    """Record human review on a prerequisite edge (2 distinct reviewers required to approve)."""
    edge = db.get(ConceptEdge, edge_id)
    if edge is None:
        raise ApiError(404, "not_found", "Concept edge not found.")
    if body.action in {"approve", "reject"}:
        cleaned_rationale = (body.rationale or "").strip()
        if len(cleaned_rationale) < 8:
            raise ApiError(
                422,
                "validation_failed",
                "A rationale of at least 8 characters is required to approve or reject an edge.",
            )
        edge.rationale = cleaned_rationale
    elif body.rationale is not None:
        edge.rationale = body.rationale.strip()

    reviewer = user.display_name.strip() or f"user-{user.id}"
    if body.action == "reject":
        if edge.reviewer_1_user_id is None:
            edge.reviewer_1 = reviewer
            edge.reviewer_1_user_id = user.id
        elif edge.reviewer_1_user_id != user.id:
            edge.reviewer_2 = reviewer
            edge.reviewer_2_user_id = user.id
        edge.status = "rejected"
        edge.reviewed_on = date.today()
    elif body.action == "approve":
        if edge.reviewer_1_user_id is None:
            edge.reviewer_1 = reviewer
            edge.reviewer_1_user_id = user.id
            # One authenticated reviewer cannot unilaterally approve an edge.
            edge.status = "draft"
        elif edge.reviewer_1_user_id != user.id:
            edge.reviewer_2 = reviewer
            edge.reviewer_2_user_id = user.id
            edge.status = "approved"
            edge.reviewed_on = date.today()
        else:
            raise ApiError(
                422,
                "two_reviewers_required",
                "Two distinct authenticated reviewers are required to approve a prerequisite edge.",
            )
    db.commit()
    return {
        "id": edge.id,
        "status": edge.status,
        "rationale": edge.rationale,
        "reviewer_1": edge.reviewer_1,
        "reviewer_2": edge.reviewer_2,
        "reviewed_on": edge.reviewed_on.isoformat() if edge.reviewed_on else None,
    }


@router.get("/misconceptions")
async def list_misconceptions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:  # noqa: B008
    pats = db.scalars(select(MisconceptionPattern).order_by(MisconceptionPattern.code)).all()
    return [
        {
            "code": p.code,
            "name": p.name,
            "statement": p.statement,
            "observed_concept_code": p.observed_concept_code,
            "suspected_gap_code": p.suspected_gap_code,
            "recommended_exercise_code": p.recommended_exercise_code,
            "recommended_visual_key": p.recommended_visual_key,
            "status": p.status,
        }
        for p in pats
    ]
