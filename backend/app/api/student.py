from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.auth.deps import require_roles
from backend.app.db.models import (
    AchievementRecord,
    Assignment,
    ClassMembership,
    Classroom,
    DiagnosisResult,
    EvidenceRecord,
    ExerciseAttempt,
    LearningGoal,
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
from backend.app.errors import ApiError
from backend.app.growth import practice_growth

router = APIRouter(prefix="/student", tags=["student"])


class GoalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period: Literal["daily", "weekly"]
    target_count: int = Field(ge=1, le=100)
    label: str = Field(min_length=3, max_length=160)
    topic_id: int | None = None


class JoinClassIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    join_code: str = Field(min_length=3, max_length=24)


class InvitationRespondIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["accept", "decline"]


def _build_recommendations(db: Session, student_id: int) -> list[dict[str, Any]]:
    """Transparent, explainable rule-based recommendations."""
    recs: list[dict[str, Any]] = []
    # 1. Repeated evidence-supported misconceptions
    ev_rows = db.scalars(
        select(EvidenceRecord)
        .join(DiagnosisResult, DiagnosisResult.id == EvidenceRecord.diagnosis_result_id)
        .join(StudentAttempt, StudentAttempt.id == DiagnosisResult.attempt_id)
        .where(StudentAttempt.student_id == student_id, EvidenceRecord.is_negated.is_(False))
    ).all()
    freq: dict[str, int] = {}
    for ev in ev_rows:
        freq[ev.misconception_code] = freq.get(ev.misconception_code, 0) + 1

    pats = {p.code: p for p in db.scalars(select(MisconceptionPattern)).all()}
    for code, count in sorted(freq.items(), key=lambda x: -x[1])[:3]:
        p = pats.get(code)
        if p is None:
            continue
        recs.append(
            {
                "kind": "revisit_concept",
                "title": f"Revisit {p.suspected_gap_code}: {p.name}",
                "reason": (
                    f"RootTrace found {count} explanation-supported match(es) for {code}. "
                    "Explore the visual model and try the paired practice exercise."
                ),
                "misconception_code": code,
                "concept_code": p.suspected_gap_code,
                "exercise_code": p.recommended_exercise_code,
                "visual_model_key": p.recommended_visual_key or "fractions",
            }
        )

    # 2. Unattempted topics matching grade / starter progression
    attempted_topic_ids = {
        lp.topic_id
        for lp in db.scalars(
            select(LearningProgress).where(LearningProgress.student_id == student_id)
        ).all()
        if lp.questions_attempted > 0
    }
    topics = db.scalars(
        select(MathTopic).order_by(MathTopic.grade_level, MathTopic.display_order)
    ).all()
    for t in topics:
        if t.id not in attempted_topic_ids:
            recs.append(
                {
                    "kind": "explore_topic",
                    "title": f"Explore Class {t.grade_level}: {t.title}",
                    "reason": "You have not attempted any questions in this topic yet.",
                    "topic_slug": t.slug,
                    "visual_model_key": t.visual_model_key,
                }
            )
            if len(recs) >= 5:
                break
    return recs


@router.get("/dashboard")
async def get_dashboard(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    attempts = db.scalars(
        select(StudentAttempt)
        .where(StudentAttempt.student_id == user.id)
        .order_by(desc(StudentAttempt.created_at))
        .limit(10)
    ).all()
    all_attempts = db.scalars(
        select(StudentAttempt).where(StudentAttempt.student_id == user.id)
    ).all()
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}

    last_attempt = attempts[0] if attempts else None
    continue_learning = None
    if last_attempt and last_attempt.question_id in questions_by_id:
        lq = questions_by_id[last_attempt.question_id]
        lt = topics_by_id.get(lq.topic_id)
        continue_learning = {
            "question_code": lq.code,
            "stem": lq.stem,
            "topic_slug": lt.slug if lt else "",
            "topic_title": lt.title if lt else "",
            "grade_level": lq.grade_level,
            "visual_model_key": lq.visual_model_key,
        }

    # Enrolled class assignments
    class_ids = [
        m.class_id
        for m in db.scalars(
            select(ClassMembership).where(
                ClassMembership.student_id == user.id, ClassMembership.status == "active"
            )
        ).all()
    ]
    assignments = (
        db.scalars(
            select(Assignment)
            .where(Assignment.class_id.in_(class_ids))
            .order_by(desc(Assignment.created_at))
        ).all()
        if class_ids
        else []
    )
    attempted_q_codes = {
        questions_by_id[a.question_id].code
        for a in all_attempts
        if a.question_id in questions_by_id
    }
    classes_by_id = {c.id: c for c in db.scalars(select(Classroom)).all()}

    ex_completed = int(
        db.scalar(
            select(func.count(func.distinct(ExerciseAttempt.exercise_id))).where(
                ExerciseAttempt.student_id == user.id, ExerciseAttempt.is_correct.is_(True)
            )
        )
        or 0
    )

    badges = db.scalars(
        select(AchievementRecord)
        .where(AchievementRecord.student_id == user.id)
        .order_by(desc(AchievementRecord.earned_at))
    ).all()

    practice_times = [a.created_at for a in all_attempts if a.is_correct is not None]
    practice_times.extend(
        db.scalars(select(ExerciseAttempt.created_at).where(ExerciseAttempt.student_id == user.id))
    )
    return {
        "growth": practice_growth(practice_times, datetime.now(UTC)),
        "welcome_name": user.display_name,
        "is_demo": user.is_demo,
        "summary": {
            "questions_attempted": len(all_attempts),
            "questions_correct": sum(1 for a in all_attempts if a.is_correct),
            "exercises_completed": ex_completed,
            "evidence_findings_count": sum(
                lp.evidence_findings_count
                for lp in db.scalars(
                    select(LearningProgress).where(LearningProgress.student_id == user.id)
                ).all()
            ),
            "note": (
                "Practice counts track activity only and do not measure conceptual understanding."
            ),
        },
        "continue_learning": continue_learning,
        "assignments": [
            {
                "id": a.id,
                "title": a.title,
                "instructions": a.instructions,
                "class_name": classes_by_id[a.class_id].name if a.class_id in classes_by_id else "",
                "question_codes": a.question_codes_json,
                "completed_count": sum(
                    1 for qc in a.question_codes_json if qc in attempted_q_codes
                ),
                "total_count": len(a.question_codes_json),
                "due_at": a.due_at.isoformat() if a.due_at else None,
            }
            for a in assignments
        ],
        "recommendations": _build_recommendations(db, user.id),
        "recent_attempts": [
            {
                "id": a.id,
                "question_code": questions_by_id[a.question_id].code
                if a.question_id in questions_by_id
                else "",
                "stem": questions_by_id[a.question_id].stem
                if a.question_id in questions_by_id
                else "",
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "confidence_label": a.confidence_label,
                "created_at": a.created_at.isoformat(),
            }
            for a in attempts
        ],
        "badges": [
            {
                "badge_code": b.badge_code,
                "title": b.title,
                "description": b.description,
                "earned_at": b.earned_at.isoformat(),
            }
            for b in badges
        ],
    }


@router.get("/progress")
async def get_progress(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    rows = db.scalars(select(LearningProgress).where(LearningProgress.student_id == user.id)).all()
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}

    now = datetime.now(UTC)
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)
    attempts = db.scalars(select(StudentAttempt).where(StudentAttempt.student_id == user.id)).all()
    daily_done = sum(
        1
        for a in attempts
        if (a.created_at.replace(tzinfo=UTC) if a.created_at.tzinfo is None else a.created_at)
        >= day_ago
    )
    weekly_done = sum(
        1
        for a in attempts
        if (a.created_at.replace(tzinfo=UTC) if a.created_at.tzinfo is None else a.created_at)
        >= week_ago
    )

    goals = db.scalars(
        select(LearningGoal).where(
            LearningGoal.student_id == user.id, LearningGoal.is_active.is_(True)
        )
    ).all()
    badges = db.scalars(
        select(AchievementRecord).where(AchievementRecord.student_id == user.id)
    ).all()

    return {
        "topics": [
            {
                "topic_id": r.topic_id,
                "topic_slug": topics_by_id[r.topic_id].slug if r.topic_id in topics_by_id else "",
                "topic_title": topics_by_id[r.topic_id].title if r.topic_id in topics_by_id else "",
                "grade_level": topics_by_id[r.topic_id].grade_level
                if r.topic_id in topics_by_id
                else 6,
                "questions_attempted": r.questions_attempted,
                "questions_correct": r.questions_correct,
                "exercises_completed": r.exercises_completed,
                "evidence_findings_count": r.evidence_findings_count,
                "last_attempt_at": r.last_attempt_at.isoformat() if r.last_attempt_at else None,
            }
            for r in rows
        ],
        "goals": [
            {
                "id": g.id,
                "period": g.period,
                "label": g.label,
                "target_count": g.target_count,
                "current_count": daily_done if g.period == "daily" else weekly_done,
            }
            for g in goals
        ],
        "badges": [
            {
                "badge_code": b.badge_code,
                "title": b.title,
                "description": b.description,
                "earned_at": b.earned_at.isoformat(),
            }
            for b in badges
        ],
        "disclaimer": (
            "Correct/incorrect counts reflect practice attempts only, "
            "not verified conceptual understanding."
        ),
    }


@router.get("/journal")
async def get_mistake_journal(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    """Return past incorrect answers and evidence-supported findings for revision."""
    attempts = db.scalars(
        select(StudentAttempt)
        .where(StudentAttempt.student_id == user.id)
        .order_by(desc(StudentAttempt.created_at))
        .limit(50)
    ).all()
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}
    pats_by_code = {p.code: p for p in db.scalars(select(MisconceptionPattern)).all()}

    entries: list[dict[str, Any]] = []
    for a in attempts:
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        ev_rows = (
            db.scalars(
                select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
            ).all()
            if diag
            else []
        )
        if a.is_correct and not ev_rows:
            continue
        if a.diagnosis_outcome == "safety_stop":
            continue
        expl = db.scalar(select(StudentExplanation).where(StudentExplanation.attempt_id == a.id))
        q = questions_by_id.get(a.question_id)
        if q is None:
            continue
        entries.append(
            {
                "attempt_id": a.id,
                "question_code": q.code,
                "stem": q.stem,
                "selected_option_key": a.selected_option_key,
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "confidence_label": a.confidence_label,
                "redacted_explanation": expl.redacted_text if expl else None,
                "solution_explanation": q.solution_explanation,
                "visual_model_key": q.visual_model_key,
                "recommended_exercise_code": diag.recommended_exercise_code if diag else None,
                "summary_message": diag.summary_message if diag else "",
                "evidence": [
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
                "created_at": a.created_at.isoformat(),
            }
        )
    return entries


@router.get("/history")
async def get_learning_history(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    attempts = db.scalars(
        select(StudentAttempt)
        .where(StudentAttempt.student_id == user.id)
        .order_by(desc(StudentAttempt.created_at))
        .limit(100)
    ).all()
    ex_attempts = db.scalars(
        select(ExerciseAttempt)
        .where(ExerciseAttempt.student_id == user.id)
        .order_by(desc(ExerciseAttempt.created_at))
        .limit(100)
    ).all()
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}
    exercises_by_id = {e.id: e for e in db.scalars(select(PracticeExercise)).all()}

    items: list[dict[str, Any]] = []
    for a in attempts:
        expl = db.scalar(select(StudentExplanation).where(StudentExplanation.attempt_id == a.id))
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        q = questions_by_id.get(a.question_id)
        items.append(
            {
                "id": a.id,
                "question_code": q.code if q else "",
                "stem": q.stem if q else "",
                "selected_option_key": a.selected_option_key,
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "redacted_explanation": (
                    None
                    if a.diagnosis_outcome == "safety_stop"
                    else (expl.redacted_text if expl else None)
                ),
                "summary_message": diag.summary_message if diag else "",
                "created_at": a.created_at.isoformat(),
            }
        )
    return {
        "question_attempts": items,
        "exercise_attempts": [
            {
                "id": ea.id,
                "exercise_code": exercises_by_id[ea.exercise_id].code
                if ea.exercise_id in exercises_by_id
                else "",
                "exercise_title": exercises_by_id[ea.exercise_id].title
                if ea.exercise_id in exercises_by_id
                else "",
                "attempt_number": ea.attempt_number,
                "is_correct": ea.is_correct,
                "created_at": ea.created_at.isoformat(),
            }
            for ea in ex_attempts
        ],
    }


@router.get("/goals")
async def list_goals(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    goals = db.scalars(
        select(LearningGoal).where(
            LearningGoal.student_id == user.id, LearningGoal.is_active.is_(True)
        )
    ).all()
    return [
        {
            "id": g.id,
            "period": g.period,
            "target_count": g.target_count,
            "label": g.label,
            "topic_id": g.topic_id,
        }
        for g in goals
    ]


@router.post("/goals", status_code=201)
async def create_goal(
    body: GoalIn,
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    goal = LearningGoal(
        student_id=user.id,
        period=body.period,
        target_count=body.target_count,
        label=body.label.strip(),
        topic_id=body.topic_id,
        is_active=True,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {
        "id": goal.id,
        "period": goal.period,
        "target_count": goal.target_count,
        "label": goal.label,
        "topic_id": goal.topic_id,
    }


@router.delete("/goals/{goal_id}")
async def delete_goal(
    goal_id: int,
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, bool]:
    goal = db.get(LearningGoal, goal_id)
    if goal is None or goal.student_id != user.id:
        raise ApiError(404, "not_found", "Goal not found.")
    goal.is_active = False
    db.commit()
    return {"ok": True}


@router.get("/recommendations")
async def get_recommendations(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    return _build_recommendations(db, user.id)


@router.get("/invitations")
async def list_invitations(
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    """Return pending teacher class invitations requiring explicit student consent."""
    rows = db.scalars(
        select(ClassMembership).where(
            ClassMembership.student_id == user.id,
            ClassMembership.status == "pending",
        )
    ).all()
    out: list[dict[str, Any]] = []
    for m in rows:
        cls = db.get(Classroom, m.class_id)
        if cls is None:
            continue
        teacher = db.get(User, cls.teacher_id)
        out.append(
            {
                "membership_id": m.id,
                "class_id": cls.id,
                "class_name": cls.name,
                "grade_level": cls.grade_level,
                "teacher_name": teacher.display_name if teacher else "Teacher",
                "status": m.status,
                "invited_at": m.joined_at.isoformat(),
            }
        )
    return out


@router.post("/invitations/{membership_id}/respond")
async def respond_invitation(
    membership_id: int,
    body: InvitationRespondIn,
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    mem = db.get(ClassMembership, membership_id)
    if mem is None or mem.student_id != user.id or mem.status != "pending":
        raise ApiError(404, "not_found", "Pending invitation not found.")
    mem.status = "active" if body.action == "accept" else "declined"
    db.commit()
    return {"membership_id": mem.id, "class_id": mem.class_id, "status": mem.status}


@router.post("/classes/join", status_code=200)
async def join_class_by_code(
    body: JoinClassIn,
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    classroom = db.scalar(
        select(Classroom).where(Classroom.join_code == body.join_code.strip().upper())
    )
    if classroom is None:
        raise ApiError(404, "not_found", "Class join code not found.")
    existing = db.scalar(
        select(ClassMembership).where(
            ClassMembership.class_id == classroom.id, ClassMembership.student_id == user.id
        )
    )
    if existing is not None:
        existing.status = "active"
    else:
        db.add(ClassMembership(class_id=classroom.id, student_id=user.id, status="active"))
    db.commit()
    return {
        "class_id": classroom.id,
        "class_name": classroom.name,
        "grade_level": classroom.grade_level,
        "status": "active",
    }
