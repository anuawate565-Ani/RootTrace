from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from backend.app.auth.deps import require_roles
from backend.app.auth.security import generate_invite_code, hash_invite_code
from backend.app.content.loader import ContentBundle
from backend.app.db.models import (
    AuthSession,
    Concept,
    ConceptEdge,
    MathTopic,
    MisconceptionPattern,
    PracticeExercise,
    Question,
    TeacherInvite,
    User,
)
from backend.app.db.session import get_db
from backend.app.errors import ApiError

router = APIRouter(prefix="/admin", tags=["admin"])


class CreateTeacherInviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_hint: str = Field(default="", max_length=255)
    school_name: str = Field(default="", max_length=160)
    expires_days: int = Field(default=14, ge=1, le=90)


class UpdateUserStatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


@router.get("/overview")
async def admin_overview(
    request: Request,
    _admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    bundle: ContentBundle = request.app.state.content
    role_rows = db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
    by_role = {str(role): int(cnt) for role, cnt in role_rows}
    edge_rows = db.execute(
        select(ConceptEdge.status, func.count(ConceptEdge.id)).group_by(ConceptEdge.status)
    ).all()
    edges_by_status = {str(status): int(cnt) for status, cnt in edge_rows}
    invite_count = int(db.scalar(select(func.count(TeacherInvite.id))) or 0)
    unused_invites = int(
        db.scalar(select(func.count(TeacherInvite.id)).where(TeacherInvite.used_at.is_(None))) or 0
    )
    return {
        "users_by_role": by_role,
        "edges_by_status": edges_by_status,
        "invites_total": invite_count,
        "invites_unused": unused_invites,
        "safety_terms_status": "placeholder" if not bundle.safety_terms else "configured",
        "safety_terms_count": len(bundle.safety_terms),
    }


@router.get("/users")
async def list_users(
    _admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    users = db.scalars(select(User).order_by(desc(User.created_at)).limit(200)).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "display_name": u.display_name,
            "role": u.role,
            "preferred_language": u.preferred_language,
            "is_demo": u.is_demo,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.patch("/users/{user_id}")
async def update_user_status(
    user_id: int,
    body: UpdateUserStatusIn,
    admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    if user_id == admin.id and not body.is_active:
        raise ApiError(422, "validation_failed", "Admin cannot deactivate their own account.")
    target = db.get(User, user_id)
    if target is None:
        raise ApiError(404, "not_found", "User not found.")
    target.is_active = body.is_active
    if not body.is_active:
        db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == target.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.get("/teacher-invites")
async def list_teacher_invites(
    _admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    invites = db.scalars(
        select(TeacherInvite).order_by(desc(TeacherInvite.created_at)).limit(100)
    ).all()
    return [
        {
            "id": inv.id,
            "email_hint": inv.email_hint,
            "school_name": inv.school_name,
            "used": inv.used_at is not None,
            "used_at": inv.used_at.isoformat() if inv.used_at else None,
            "expires_at": inv.expires_at.isoformat(),
            "created_at": inv.created_at.isoformat(),
        }
        for inv in invites
    ]


@router.post("/teacher-invites", status_code=201)
async def create_teacher_invite(
    body: CreateTeacherInviteIn,
    admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    raw_code = generate_invite_code()
    expires_at = datetime.now(UTC) + timedelta(days=body.expires_days)
    inv = TeacherInvite(
        code_hash=hash_invite_code(raw_code),
        email_hint=body.email_hint.strip().lower(),
        school_name=body.school_name.strip(),
        created_by_user_id=admin.id,
        expires_at=expires_at,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {
        "id": inv.id,
        "invite_code": raw_code,
        "email_hint": inv.email_hint,
        "school_name": inv.school_name,
        "expires_at": inv.expires_at.isoformat(),
        "note": "Share securely with the invited educator. This code is shown once only.",
    }


@router.get("/catalog-summary")
async def catalog_summary(
    _admin: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    def _counts(model: Any, field: Any) -> dict[str, int]:
        rows = db.execute(select(field, func.count(model.id)).group_by(field)).all()
        return {str(row[0]): int(str(row[1])) for row in rows}

    return {
        "topics": _counts(MathTopic, MathTopic.curriculum_status),
        "concepts": _counts(Concept, Concept.status),
        "edges": _counts(ConceptEdge, ConceptEdge.status),
        "misconceptions": _counts(MisconceptionPattern, MisconceptionPattern.status),
        "exercises": _counts(PracticeExercise, PracticeExercise.status),
        "questions": _counts(Question, Question.status),
    }
