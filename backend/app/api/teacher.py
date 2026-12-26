from __future__ import annotations

import random
import string
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.auth.deps import (
    ensure_teacher_can_view_student,
    ensure_teacher_owns_class,
    require_roles,
)
from backend.app.db.models import (
    Assignment,
    ClassMembership,
    Classroom,
    DiagnosisResult,
    EvidenceRecord,
    ExerciseAttempt,
    LearningProgress,
    MathTopic,
    MisconceptionPattern,
    Question,
    QuestionOption,
    StudentAttempt,
    StudentExplanation,
    TeacherFeedback,
    User,
)
from backend.app.db.session import get_db
from backend.app.errors import ApiError

router = APIRouter(prefix="/teacher", tags=["teacher"])


class ClassCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    grade_level: int = Field(ge=5, le=8)
    academic_year: str = Field(default="2026-27", max_length=20)
    description: str = Field(default="", max_length=300)


class EnrollStudentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=255)


class AssignmentCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_id: int
    title: str = Field(min_length=3, max_length=160)
    instructions: str = Field(default="", max_length=600)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_codes: list[str] = Field(min_length=1, max_length=20)
    topic_slug: str | None = None
    due_at: str | None = None


class TeacherFeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagnosis_result_id: int
    evidence_record_id: int | None = None
    verdict: Literal["useful", "incorrect", "needs_review", "flag_relationship"]
    comment: str = Field(default="", max_length=600)


class GenerateQuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic_kind: Literal["equivalent_fraction", "percent_of", "linear_equation", "cuboid_volume"]
    grade_level: int = Field(default=6, ge=5, le=8)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    seed: int = Field(default=42, ge=1, le=99999)


class DraftOptionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1, max_length=8)
    label: str = Field(min_length=1, max_length=240)
    value: str | None = Field(default=None, max_length=64)
    text: str | None = Field(default=None, max_length=240)
    is_correct: bool
    misconception_code: str | None = Field(default=None, max_length=32)


class SaveDraftQuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic_slug: str
    grade_level: int = Field(ge=5, le=8)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    stem: str = Field(min_length=8, max_length=400)
    options: list[DraftOptionIn] = Field(min_length=2, max_length=4)
    check_expr: str = Field(min_length=3, max_length=120)
    hint: str = Field(min_length=3, max_length=240)
    solution_explanation: str = Field(min_length=3, max_length=400)
    expected_reasoning: str = Field(default="", max_length=400)
    visual_model_key: str | None = None


def _teacher_classes(db: Session, teacher: User) -> list[Classroom]:
    if teacher.role == "admin":
        return list(db.scalars(select(Classroom).order_by(desc(Classroom.created_at))).all())
    return list(
        db.scalars(
            select(Classroom)
            .where(Classroom.teacher_id == teacher.id)
            .order_by(desc(Classroom.created_at))
        ).all()
    )


def _generate_join_code(db: Session, grade: int) -> str:
    for _ in range(20):
        suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
        code = f"G{grade}-{suffix}"
        if db.scalar(select(Classroom).where(Classroom.join_code == code)) is None:
            return code
    return f"G{grade}-NEW1"


@router.get("/overview")
async def get_overview(
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    classes = _teacher_classes(db, teacher)
    class_ids = [c.id for c in classes]
    memberships = (
        db.scalars(
            select(ClassMembership).where(
                ClassMembership.class_id.in_(class_ids), ClassMembership.status == "active"
            )
        ).all()
        if class_ids
        else []
    )
    student_ids = list({m.student_id for m in memberships})
    attempts = (
        db.scalars(select(StudentAttempt).where(StudentAttempt.student_id.in_(student_ids))).all()
        if student_ids
        else []
    )
    assignments = (
        db.scalars(
            select(Assignment)
            .where(Assignment.class_id.in_(class_ids))
            .order_by(desc(Assignment.created_at))
            .limit(5)
        ).all()
        if class_ids
        else []
    )

    confirmed_count = sum(
        1
        for a in attempts
        if a.diagnosis_outcome
        in {"evidence_supported_finding", "correct_with_conflicting_reasoning"}
    )
    tentative_count = sum(1 for a in attempts if a.diagnosis_outcome == "tentative_pattern")

    return {
        "teacher_name": teacher.display_name,
        "is_demo": teacher.is_demo,
        "counts": {
            "classes": len(classes),
            "students": len(student_ids),
            "attempts": len(attempts),
            "evidence_supported_findings": confirmed_count,
            "tentative_patterns": tentative_count,
            "assignments": len(assignments),
        },
        "classes": [
            {
                "id": c.id,
                "name": c.name,
                "grade_level": c.grade_level,
                "join_code": c.join_code,
                "is_demo": c.is_demo,
                "student_count": sum(1 for m in memberships if m.class_id == c.id),
            }
            for c in classes
        ],
        "recent_assignments": [
            {
                "id": a.id,
                "class_id": a.class_id,
                "title": a.title,
                "difficulty": a.difficulty,
                "question_count": len(a.question_codes_json),
                "due_at": a.due_at.isoformat() if a.due_at else None,
            }
            for a in assignments
        ],
    }


@router.get("/classes")
async def list_classes(
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    classes = _teacher_classes(db, teacher)
    memberships = db.scalars(
        select(ClassMembership).where(ClassMembership.status == "active")
    ).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "grade_level": c.grade_level,
            "join_code": c.join_code,
            "academic_year": c.academic_year,
            "description": c.description,
            "is_demo": c.is_demo,
            "student_count": sum(1 for m in memberships if m.class_id == c.id),
        }
        for c in classes
    ]


@router.post("/classes", status_code=201)
async def create_class(
    body: ClassCreateIn,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    classroom = Classroom(
        name=body.name.strip(),
        grade_level=body.grade_level,
        join_code=_generate_join_code(db, body.grade_level),
        teacher_id=teacher.id,
        academic_year=body.academic_year,
        description=body.description.strip(),
        is_demo=False,
    )
    db.add(classroom)
    db.commit()
    db.refresh(classroom)
    return {
        "id": classroom.id,
        "name": classroom.name,
        "grade_level": classroom.grade_level,
        "join_code": classroom.join_code,
        "academic_year": classroom.academic_year,
        "description": classroom.description,
        "student_count": 0,
    }


@router.get("/classes/{class_id}/students")
async def list_class_students(
    class_id: int,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    ensure_teacher_owns_class(db, teacher, class_id)
    members = db.scalars(
        select(ClassMembership).where(
            ClassMembership.class_id == class_id, ClassMembership.status == "active"
        )
    ).all()
    results: list[dict[str, Any]] = []
    for m in members:
        student = db.get(User, m.student_id)
        if student is None:
            continue
        attempts = db.scalars(
            select(StudentAttempt).where(StudentAttempt.student_id == student.id)
        ).all()
        ex_done = int(
            db.scalar(
                select(func.count(func.distinct(ExerciseAttempt.exercise_id))).where(
                    ExerciseAttempt.student_id == student.id,
                    ExerciseAttempt.is_correct.is_(True),
                )
            )
            or 0
        )
        results.append(
            {
                "id": student.id,
                "display_name": student.display_name,
                "email": student.email,
                "is_demo": student.is_demo,
                "questions_attempted": len(attempts),
                "questions_correct": sum(1 for a in attempts if a.is_correct),
                "exercises_completed": ex_done,
                "evidence_findings": sum(
                    1
                    for a in attempts
                    if a.diagnosis_outcome
                    in {"evidence_supported_finding", "correct_with_conflicting_reasoning"}
                ),
            }
        )
    return results


@router.get("/classes/{class_id}/invitations")
async def list_class_invitations(
    class_id: int,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    """Return pending/declined invitation metadata without exposing student activity."""
    ensure_teacher_owns_class(db, teacher, class_id)
    members = db.scalars(
        select(ClassMembership).where(
            ClassMembership.class_id == class_id,
            ClassMembership.status.in_(["pending", "declined"]),
        )
    ).all()
    out: list[dict[str, Any]] = []
    for m in members:
        student = db.get(User, m.student_id)
        if student is None:
            continue
        out.append(
            {
                "membership_id": m.id,
                "student_id": student.id,
                "display_name": student.display_name,
                "email": student.email,
                "status": m.status,
                "invited_at": m.joined_at.isoformat(),
            }
        )
    return out


@router.post("/classes/{class_id}/students", status_code=201)
async def add_student_to_class(
    class_id: int,
    body: EnrollStudentIn,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    """Create a consent-gated pending invitation; never enrolls unilaterally."""
    ensure_teacher_owns_class(db, teacher, class_id)
    student = db.scalar(
        select(User).where(User.email == body.email.strip().lower(), User.role == "student")
    )
    if student is None:
        raise ApiError(404, "not_found", "No student account found with that email.")
    existing = db.scalar(
        select(ClassMembership).where(
            ClassMembership.class_id == class_id, ClassMembership.student_id == student.id
        )
    )
    if existing is not None and existing.status == "active":
        return {
            "class_id": class_id,
            "student_id": student.id,
            "display_name": student.display_name,
            "status": "active",
            "note": "Student is already actively enrolled in this class.",
        }
    if existing is not None:
        existing.status = "pending"
    else:
        db.add(ClassMembership(class_id=class_id, student_id=student.id, status="pending"))
    db.commit()
    return {
        "class_id": class_id,
        "student_id": student.id,
        "display_name": student.display_name,
        "status": "pending",
        "note": "Invitation sent. Student must accept before records are visible to this class.",
    }


@router.delete("/classes/{class_id}/students/{student_id}")
async def remove_student_from_class(
    class_id: int,
    student_id: int,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, bool]:
    ensure_teacher_owns_class(db, teacher, class_id)
    mem = db.scalar(
        select(ClassMembership).where(
            ClassMembership.class_id == class_id, ClassMembership.student_id == student_id
        )
    )
    if mem is None:
        raise ApiError(404, "not_found", "Student is not in this class.")
    mem.status = "removed"
    db.commit()
    return {"ok": True}


@router.get("/students/{student_id}")
async def get_student_detail(
    student_id: int,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    student = ensure_teacher_can_view_student(db, teacher, student_id)
    attempts = db.scalars(
        select(StudentAttempt)
        .where(StudentAttempt.student_id == student.id)
        .order_by(desc(StudentAttempt.created_at))
        .limit(50)
    ).all()
    progress = db.scalars(
        select(LearningProgress).where(LearningProgress.student_id == student.id)
    ).all()
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}

    items = []
    for a in attempts:
        if a.diagnosis_outcome == "safety_stop":
            # Never expose safety-stop text or findings in teacher views
            continue
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        expl = db.scalar(select(StudentExplanation).where(StudentExplanation.attempt_id == a.id))
        ev_rows = (
            db.scalars(
                select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
            ).all()
            if diag
            else []
        )
        q = questions_by_id.get(a.question_id)
        items.append(
            {
                "attempt_id": a.id,
                "diagnosis_result_id": diag.id if diag else None,
                "question_code": q.code if q else "",
                "stem": q.stem if q else "",
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "confidence_label": a.confidence_label,
                "redacted_explanation": expl.redacted_text if expl else None,
                "evidence": [
                    {
                        "id": ev.id,
                        "misconception_code": ev.misconception_code,
                        "quote": ev.quote,
                        "source": ev.source,
                        "strength": ev.strength,
                    }
                    for ev in ev_rows
                ],
                "created_at": a.created_at.isoformat(),
            }
        )
    return {
        "student": {
            "id": student.id,
            "display_name": student.display_name,
            "is_demo": student.is_demo,
        },
        "topics": [
            {
                "topic_title": topics_by_id[p.topic_id].title if p.topic_id in topics_by_id else "",
                "grade_level": topics_by_id[p.topic_id].grade_level
                if p.topic_id in topics_by_id
                else 6,
                "questions_attempted": p.questions_attempted,
                "questions_correct": p.questions_correct,
                "exercises_completed": p.exercises_completed,
                "evidence_findings_count": p.evidence_findings_count,
            }
            for p in progress
        ],
        "attempts": items,
    }


@router.get("/insights")
async def get_class_insights(
    class_id: int | None = Query(default=None),
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    classes = (
        [ensure_teacher_owns_class(db, teacher, class_id)]
        if class_id is not None
        else _teacher_classes(db, teacher)
    )
    class_ids = [c.id for c in classes]
    members = (
        db.scalars(
            select(ClassMembership).where(
                ClassMembership.class_id.in_(class_ids), ClassMembership.status == "active"
            )
        ).all()
        if class_ids
        else []
    )
    student_ids = list({m.student_id for m in members})
    attempts = (
        db.scalars(select(StudentAttempt).where(StudentAttempt.student_id.in_(student_ids))).all()
        if student_ids
        else []
    )
    pats = {p.code: p for p in db.scalars(select(MisconceptionPattern)).all()}
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}

    confirmed_by_code: dict[str, int] = {}
    tentative_by_code: dict[str, int] = {}
    topic_stats: dict[int, dict[str, int]] = {}

    for a in attempts:
        if a.diagnosis_outcome == "safety_stop":
            continue
        q = questions_by_id.get(a.question_id)
        if q:
            st = topic_stats.setdefault(q.topic_id, {"attempted": 0, "incorrect": 0})
            st["attempted"] += 1
            if not a.is_correct:
                st["incorrect"] += 1
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        if diag is None:
            continue
        ev_rows = db.scalars(
            select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
        ).all()
        if ev_rows:
            for ev in ev_rows:
                confirmed_by_code[ev.misconception_code] = (
                    confirmed_by_code.get(ev.misconception_code, 0) + 1
                )
        else:
            for pc in diag.pattern_checks_json:
                mc = pc.get("misconception_id")
                if isinstance(mc, str):
                    tentative_by_code[mc] = tentative_by_code.get(mc, 0) + 1

    return {
        "disclaimer": (
            "Tentative patterns reflect answer or reasoning selections without written evidence "
            "and must never be treated as confirmed misconceptions."
        ),
        "evidence_supported_patterns": [
            {
                "misconception_code": code,
                "name": pats[code].name if code in pats else code,
                "count": count,
                "status": "evidence_supported",
            }
            for code, count in sorted(confirmed_by_code.items(), key=lambda x: -x[1])
        ],
        "tentative_patterns": [
            {
                "misconception_code": code,
                "name": pats[code].name if code in pats else code,
                "count": count,
                "status": "tentative_unconfirmed",
            }
            for code, count in sorted(tentative_by_code.items(), key=lambda x: -x[1])
        ],
        "topics_needing_revision": [
            {
                "topic_id": tid,
                "topic_title": topics_by_id[tid].title if tid in topics_by_id else "",
                "grade_level": topics_by_id[tid].grade_level if tid in topics_by_id else 6,
                "attempts": st["attempted"],
                "incorrect_attempts": st["incorrect"],
            }
            for tid, st in sorted(topic_stats.items(), key=lambda x: -x[1]["incorrect"])
        ],
    }


@router.get("/assignments")
async def list_assignments(
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    classes = _teacher_classes(db, teacher)
    class_map = {c.id: c for c in classes}
    assignments = (
        db.scalars(
            select(Assignment)
            .where(Assignment.class_id.in_(list(class_map)))
            .order_by(desc(Assignment.created_at))
        ).all()
        if class_map
        else []
    )
    return [
        {
            "id": a.id,
            "class_id": a.class_id,
            "class_name": class_map[a.class_id].name if a.class_id in class_map else "",
            "title": a.title,
            "instructions": a.instructions,
            "difficulty": a.difficulty,
            "question_codes": a.question_codes_json,
            "due_at": a.due_at.isoformat() if a.due_at else None,
            "created_at": a.created_at.isoformat(),
        }
        for a in assignments
    ]


@router.post("/assignments", status_code=201)
async def create_assignment(
    body: AssignmentCreateIn,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    ensure_teacher_owns_class(db, teacher, body.class_id)
    known_codes = set(
        db.scalars(select(Question.code).where(Question.code.in_(body.question_codes))).all()
    )
    missing_codes = [c for c in body.question_codes if c not in known_codes]
    if missing_codes:
        raise ApiError(
            422,
            "validation_failed",
            f"Unknown question code(s): {', '.join(missing_codes)}",
        )
    topic_id = None
    if body.topic_slug:
        t = db.scalar(select(MathTopic).where(MathTopic.slug == body.topic_slug))
        topic_id = t.id if t else None
    due_dt = None
    if body.due_at:
        try:
            due_dt = datetime.fromisoformat(body.due_at)
        except ValueError as exc:
            raise ApiError(422, "validation_failed", "Invalid due_at ISO date.") from exc

    a = Assignment(
        class_id=body.class_id,
        teacher_id=teacher.id,
        topic_id=topic_id,
        title=body.title.strip(),
        instructions=body.instructions.strip(),
        difficulty=body.difficulty,
        question_codes_json=body.question_codes,
        due_at=due_dt,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {
        "id": a.id,
        "class_id": a.class_id,
        "title": a.title,
        "difficulty": a.difficulty,
        "question_codes": a.question_codes_json,
        "due_at": a.due_at.isoformat() if a.due_at else None,
    }


@router.get("/reviews")
async def list_reviews_queue(
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    classes = _teacher_classes(db, teacher)
    class_ids = [c.id for c in classes]
    members = (
        db.scalars(
            select(ClassMembership).where(
                ClassMembership.class_id.in_(class_ids), ClassMembership.status == "active"
            )
        ).all()
        if class_ids
        else []
    )
    student_ids = list({m.student_id for m in members})
    if not student_ids:
        return []

    attempts = db.scalars(
        select(StudentAttempt)
        .where(
            StudentAttempt.student_id.in_(student_ids),
            StudentAttempt.diagnosis_outcome != "safety_stop",
        )
        .order_by(desc(StudentAttempt.created_at))
        .limit(40)
    ).all()
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}
    students_by_id = {
        u.id: u for u in db.scalars(select(User).where(User.id.in_(student_ids))).all()
    }

    queue: list[dict[str, Any]] = []
    for a in attempts:
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        if diag is None:
            continue
        expl = db.scalar(select(StudentExplanation).where(StudentExplanation.attempt_id == a.id))
        if expl is None or expl.redacted_text is None:
            continue
        ev_rows = db.scalars(
            select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
        ).all()
        fb_rows = db.scalars(
            select(TeacherFeedback).where(TeacherFeedback.diagnosis_result_id == diag.id)
        ).all()
        q = questions_by_id.get(a.question_id)
        s = students_by_id.get(a.student_id)
        queue.append(
            {
                "attempt_id": a.id,
                "diagnosis_result_id": diag.id,
                "student_id": a.student_id,
                "student_name": s.display_name if s else "",
                "question_code": q.code if q else "",
                "stem": q.stem if q else "",
                "selected_option_key": a.selected_option_key,
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "created_at": a.created_at.isoformat(),
                "redacted_explanation": expl.redacted_text,
                "evidence": [
                    {
                        "id": ev.id,
                        "misconception_code": ev.misconception_code,
                        "quote": ev.quote,
                        "source": ev.source,
                    }
                    for ev in ev_rows
                ],
                "feedback": [
                    {
                        "id": fb.id,
                        "verdict": fb.verdict,
                        "comment": fb.comment,
                        "created_at": fb.created_at.isoformat(),
                    }
                    for fb in fb_rows
                ],
            }
        )
    return queue


@router.post("/reviews", status_code=201)
async def submit_teacher_feedback(
    body: TeacherFeedbackIn,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    diag = db.get(DiagnosisResult, body.diagnosis_result_id)
    if diag is None:
        raise ApiError(404, "not_found", "Diagnosis record not found.")
    attempt = db.get(StudentAttempt, diag.attempt_id)
    if attempt is None:
        raise ApiError(404, "not_found", "Attempt not found.")
    ensure_teacher_can_view_student(db, teacher, attempt.student_id)
    if body.evidence_record_id is not None:
        ev = db.get(EvidenceRecord, body.evidence_record_id)
        if ev is None or ev.diagnosis_result_id != diag.id:
            raise ApiError(
                422,
                "validation_failed",
                "evidence_record_id does not belong to this diagnosis record.",
            )

    fb = TeacherFeedback(
        teacher_id=teacher.id,
        student_id=attempt.student_id,
        diagnosis_result_id=diag.id,
        evidence_record_id=body.evidence_record_id,
        verdict=body.verdict,
        comment=body.comment.strip(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {
        "id": fb.id,
        "verdict": fb.verdict,
        "comment": fb.comment,
        "note": "Saved for human review; teacher feedback is not treated as automated validation.",
    }


@router.post("/questions/generate")
async def generate_draft_question(
    body: GenerateQuestionIn,
    _teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
) -> dict[str, Any]:
    """Deterministic template generator requiring teacher review before saving."""
    rng = random.Random(body.seed)
    if body.topic_kind == "equivalent_fraction":
        n = rng.randint(1, 4)
        d = rng.randint(n + 1, 7)
        k = rng.randint(2, 4)
        ans = f"{n * k}/{d * k}"
        add_err = f"{n + 1}/{d + 1}"
        other = f"{n}/{d * k}"
        return {
            "topic_slug": "c6-fractions",
            "grade_level": body.grade_level,
            "difficulty": body.difficulty,
            "stem": f"Which fraction is equal to {n}/{d}?",
            "check_expr": f"equals {n}/{d}",
            "options": [
                {"key": "A", "label": ans, "value": ans, "is_correct": True},
                {
                    "key": "B",
                    "label": add_err,
                    "value": add_err,
                    "is_correct": False,
                    "misconception_code": "M06",
                },
                {"key": "C", "label": other, "value": other, "is_correct": False},
            ],
            "hint": f"Multiply both the top and bottom numbers of {n}/{d} by {k}.",
            "solution_explanation": f"({n} × {k})/({d} × {k}) = {ans}, so {ans} equals {n}/{d}.",
            "expected_reasoning": (
                f"Both numerator and denominator are scaled by the same factor {k}."
            ),
            "visual_model_key": "fractions",
            "validation_note": (
                "Generated via deterministic local template. Review math before saving as draft."
            ),
        }
    if body.topic_kind == "percent_of":
        pct = rng.choice([10, 20, 25, 50, 75])
        base = rng.choice([40, 60, 80, 120, 200])
        val = int(base * pct / 100)
        d1 = pct if pct != val else val + 5
        d2 = val + 10
        while d2 in {val, d1}:
            d2 += 5
        return {
            "topic_slug": "c7-percentages",
            "grade_level": body.grade_level,
            "difficulty": body.difficulty,
            "stem": f"What is {pct}% of {base}?",
            "check_expr": f"equals {val}",
            "options": [
                {"key": "A", "label": str(val), "value": str(val), "is_correct": True},
                {
                    "key": "B",
                    "label": str(d1),
                    "value": str(d1),
                    "is_correct": False,
                    "misconception_code": "PCT-M01",
                },
                {"key": "C", "label": str(d2), "value": str(d2), "is_correct": False},
            ],
            "hint": f"Compute ({pct}/100) × {base}.",
            "solution_explanation": f"{pct}% of {base} = ({pct} × {base}) ÷ 100 = {val}.",
            "expected_reasoning": "Convert percentage to a fraction out of 100 and multiply.",
            "visual_model_key": "ratios",
            "validation_note": (
                "Generated via deterministic local template. Review math before saving as draft."
            ),
        }
    if body.topic_kind == "linear_equation":
        a = rng.randint(2, 5)
        x = rng.randint(2, 9)
        b = rng.randint(1, 9)
        c = a * x + b
        d1 = (c + b) // a
        while d1 == x:
            d1 += 1
        d2 = c - b
        while d2 in {x, d1}:
            d2 += 1
        return {
            "topic_slug": "c7-basic-equations",
            "grade_level": body.grade_level,
            "difficulty": body.difficulty,
            "stem": f"Solve for x: {a}x + {b} = {c}",
            "check_expr": f"equals {x}",
            "options": [
                {"key": "A", "label": str(x), "value": str(x), "is_correct": True},
                {
                    "key": "B",
                    "label": str(d1),
                    "value": str(d1),
                    "is_correct": False,
                    "misconception_code": "EQN-M01",
                },
                {"key": "C", "label": str(d2), "value": str(d2), "is_correct": False},
            ],
            "hint": f"Subtract {b} from both sides first, then divide by {a}.",
            "solution_explanation": f"{a}x = {c - b}, so x = {c - b} ÷ {a} = {x}.",
            "expected_reasoning": "Use inverse operations on both sides to keep the balance.",
            "visual_model_key": "algebra",
            "validation_note": (
                "Generated via deterministic local template. Review math before saving as draft."
            ),
        }
    l_dim = rng.randint(2, 6)
    w_dim = rng.randint(2, 5)
    h_dim = rng.randint(2, 5)
    vol = l_dim * w_dim * h_dim
    d_add = l_dim + w_dim + h_dim
    if d_add == vol:
        d_add += 1
    d_area = l_dim * w_dim
    while d_area in {vol, d_add}:
        d_area += 2
    return {
        "topic_slug": "c8-mensuration",
        "grade_level": body.grade_level,
        "difficulty": body.difficulty,
        "stem": (
            f"What is the volume of a cuboid with dimensions {l_dim} cm × {w_dim} cm × {h_dim} cm?"
        ),
        "check_expr": f"text {vol} cm³",
        "options": [
            {"key": "A", "label": f"{vol} cm³", "text": f"{vol} cm³", "is_correct": True},
            {
                "key": "B",
                "label": f"{d_add} cm³",
                "text": f"{d_add} cm³",
                "is_correct": False,
                "misconception_code": "MEN-M01",
            },
            {
                "key": "C",
                "label": f"{d_area} cm³",
                "text": f"{d_area} cm³",
                "is_correct": False,
            },
        ],
        "hint": "Multiply length × width × height.",
        "solution_explanation": f"Volume = {l_dim} × {w_dim} × {h_dim} = {vol} cm³.",
        "expected_reasoning": "Count unit cubes across all three dimensions.",
        "visual_model_key": "geometry",
        "validation_note": (
            "Generated via deterministic local template. Review math before saving as draft."
        ),
    }


@router.post("/questions", status_code=201)
async def save_draft_question(
    body: SaveDraftQuestionIn,
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    topic = db.scalar(select(MathTopic).where(MathTopic.slug == body.topic_slug))
    if topic is None:
        raise ApiError(422, "validation_failed", "Unknown topic_slug.")
    correct_count = sum(1 for o in body.options if o.is_correct)
    if correct_count != 1:
        raise ApiError(422, "validation_failed", "Exactly one option must be marked correct.")
    keys = [o.key.strip() for o in body.options]
    if len(keys) != len(set(keys)):
        raise ApiError(422, "validation_failed", "Option keys must be unique.")

    code = f"TCH-{body.grade_level}-{''.join(random.choices(string.digits, k=4))}"
    q = Question(
        code=code,
        topic_id=topic.id,
        grade_level=body.grade_level,
        difficulty=body.difficulty,
        stem=body.stem.strip(),
        question_type="mcq",
        check_expr=body.check_expr.strip(),
        expected_reasoning=body.expected_reasoning.strip(),
        solution_explanation=body.solution_explanation.strip(),
        hint=body.hint.strip(),
        visual_model_key=body.visual_model_key or topic.visual_model_key,
        source="teacher_generated",
        status="draft",
        author_id=teacher.id,
    )
    db.add(q)
    db.flush()
    for opt in body.options:
        db.add(
            QuestionOption(
                question_id=q.id,
                option_key=opt.key.strip(),
                label=opt.label.strip(),
                value=opt.value,
                text=opt.text,
                is_correct=opt.is_correct,
                misconception_code=opt.misconception_code or None,
            )
        )
    db.commit()
    return {"code": q.code, "status": q.status, "stem": q.stem}
