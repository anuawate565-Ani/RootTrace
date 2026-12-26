from __future__ import annotations

import csv
import io
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.app.auth.deps import ensure_teacher_owns_class, require_roles
from backend.app.config import Settings
from backend.app.db.models import (
    ClassMembership,
    DiagnosisResult,
    EvidenceRecord,
    LearningProgress,
    MathTopic,
    Question,
    StudentAttempt,
    User,
)
from backend.app.db.session import get_db

router = APIRouter(tags=["reports"])

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _csv_safe(value: Any) -> Any:
    """Neutralize spreadsheet formula injection in exported CSV text cells."""
    if isinstance(value, str) and value.startswith(_CSV_FORMULA_PREFIXES):
        return f"'{value}"
    return value


@router.get("/reports/student/me", response_model=None)
async def student_report(
    format: Literal["json", "csv"] = Query(default="json"),
    user: User = Depends(require_roles("student")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> Any:
    attempts = db.scalars(
        select(StudentAttempt)
        .where(
            StudentAttempt.student_id == user.id,
            StudentAttempt.diagnosis_outcome != "safety_stop",
        )
        .order_by(desc(StudentAttempt.created_at))
    ).all()
    questions_by_id = {q.id: q for q in db.scalars(select(Question)).all()}
    topics_by_id = {t.id: t for t in db.scalars(select(MathTopic)).all()}
    rows: list[dict[str, Any]] = []
    for a in attempts:
        q = questions_by_id.get(a.question_id)
        t = topics_by_id.get(q.topic_id) if q else None
        diag = db.scalar(select(DiagnosisResult).where(DiagnosisResult.attempt_id == a.id))
        ev_codes = (
            [
                e.misconception_code
                for e in db.scalars(
                    select(EvidenceRecord).where(EvidenceRecord.diagnosis_result_id == diag.id)
                ).all()
            ]
            if diag
            else []
        )
        rows.append(
            {
                "question_code": q.code if q else "",
                "topic": t.title if t else "",
                "grade": q.grade_level if q else "",
                "is_correct": a.is_correct,
                "outcome": a.diagnosis_outcome,
                "evidence_codes": ";".join(ev_codes),
                "date": a.created_at.date().isoformat(),
            }
        )

    if format == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=[
                "date",
                "grade",
                "topic",
                "question_code",
                "is_correct",
                "outcome",
                "evidence_codes",
            ],
        )
        writer.writeheader()
        writer.writerows([{k: _csv_safe(v) for k, v in row.items()} for row in rows])
        return PlainTextResponse(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="roottrace-student-report.csv"'},
        )

    return {
        "student_name": user.display_name,
        "disclaimer": "Practice activity summary only; not a measure of conceptual understanding.",
        "rows": rows,
    }


@router.get("/reports/teacher/class/{class_id}", response_model=None)
async def teacher_class_report(
    class_id: int,
    format: Literal["json", "csv"] = Query(default="json"),
    teacher: User = Depends(require_roles("teacher", "admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> Any:
    classroom = ensure_teacher_owns_class(db, teacher, class_id)
    members = db.scalars(
        select(ClassMembership).where(
            ClassMembership.class_id == class_id, ClassMembership.status == "active"
        )
    ).all()
    rows: list[dict[str, Any]] = []
    for m in members:
        student = db.get(User, m.student_id)
        if student is None:
            continue
        progress = db.scalars(
            select(LearningProgress).where(LearningProgress.student_id == student.id)
        ).all()
        rows.append(
            {
                "student_label": student.display_name,
                "questions_attempted": sum(p.questions_attempted for p in progress),
                "questions_correct": sum(p.questions_correct for p in progress),
                "exercises_completed": sum(p.exercises_completed for p in progress),
                "evidence_supported_findings": sum(p.evidence_findings_count for p in progress),
            }
        )

    if format == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=[
                "student_label",
                "questions_attempted",
                "questions_correct",
                "exercises_completed",
                "evidence_supported_findings",
            ],
        )
        writer.writeheader()
        writer.writerows([{k: _csv_safe(v) for k, v in row.items()} for row in rows])
        return PlainTextResponse(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="roottrace-class-{class_id}-report.csv"'
                )
            },
        )

    return {
        "class_name": classroom.name,
        "grade_level": classroom.grade_level,
        "disclaimer": (
            "Report contains practice activity and evidence-supported findings only; "
            "tentative patterns are excluded from confirmed misconception counts."
        ),
        "students": rows,
    }


@router.get("/platform/verifier-status")
async def verifier_status(request: Request) -> dict[str, Any]:
    cfg: Settings = request.app.state.settings
    return {
        "primary_engine": "deterministic_rules",
        "optional_verifier": "gemini_rest",
        "enabled": cfg.llm_enabled,
        "configured": bool(cfg.gemini_api_key and cfg.gemini_model),
        "real_student_data_allowed": cfg.llm_allow_real_student_data,
        "note": (
            "Rule-based engine is always the primary authority. Gemini is disabled by default "
            "and requires explicit feature-flag and data-use gate approval."
        ),
    }
