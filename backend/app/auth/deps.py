from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.auth.security import SESSION_COOKIE_NAME, decode_access_token
from backend.app.db.models import AuthSession, ClassMembership, Classroom, User
from backend.app.db.session import get_db
from backend.app.errors import ApiError


def _extract_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    return None


def _resolve_user(request: Request, db: Session) -> User | None:
    token = _extract_token(request)
    if not token:
        return None
    secret_key: str = request.app.state.auth_secret_key
    claims = decode_access_token(token, secret_key)
    if claims is None:
        return None
    jti = claims.get("jti")
    sub = claims.get("sub")
    if not isinstance(jti, str) or not isinstance(sub, str) or not sub.isdigit():
        return None

    sess = db.scalar(select(AuthSession).where(AuthSession.token_jti == jti))
    if sess is None or sess.revoked_at is not None:
        return None
    expires_at = sess.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        return None

    user = db.get(User, int(sub))
    if user is None or not user.is_active:
        return None
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:  # noqa: B008
    """Return the authenticated user if a valid token/cookie is present, else None."""
    return _resolve_user(request, db)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:  # noqa: B008
    """Require an authenticated active user session."""
    user = _resolve_user(request, db)
    if user is None:
        raise ApiError(401, "unauthorized", "Authentication required.")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Build a FastAPI dependency restricting an endpoint to the specified roles."""

    def _checker(user: User = Depends(get_current_user)) -> User:  # noqa: B008
        if user.role not in allowed_roles:
            raise ApiError(403, "forbidden", "You do not have permission to access this resource.")
        return user

    return _checker


def ensure_teacher_owns_class(db: Session, teacher: User, class_id: int) -> Classroom:
    """Verify teacher owns the class (or user is admin)."""
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise ApiError(404, "not_found", "Class not found.")
    if teacher.role != "admin" and classroom.teacher_id != teacher.id:
        raise ApiError(403, "forbidden", "You are not authorized for this class.")
    return classroom


def ensure_teacher_can_view_student(db: Session, teacher: User, student_id: int) -> User:
    """Verify student is enrolled in at least one active class taught by teacher (or admin)."""
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise ApiError(404, "not_found", "Student not found.")
    if teacher.role == "admin":
        return student
    stmt = (
        select(ClassMembership.id)
        .join(Classroom, Classroom.id == ClassMembership.class_id)
        .where(
            Classroom.teacher_id == teacher.id,
            ClassMembership.student_id == student_id,
            ClassMembership.status == "active",
        )
    )
    if db.scalar(stmt) is None:
        raise ApiError(403, "forbidden", "Student is not in any of your classes.")
    return student
