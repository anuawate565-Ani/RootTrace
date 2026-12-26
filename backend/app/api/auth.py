from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.auth.deps import get_current_user
from backend.app.auth.security import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    create_access_token,
    generate_csrf_token,
    hash_identifier,
    hash_invite_code,
    hash_password,
    verify_password,
)
from backend.app.config import Settings
from backend.app.db.models import (
    AuthSession,
    ClassMembership,
    Classroom,
    ConsentRecord,
    LearningGoal,
    StudentProfile,
    TeacherInvite,
    TeacherProfile,
    User,
)
from backend.app.db.session import get_db
from backend.app.errors import ApiError
from backend.app.ratelimit import DatabaseRateLimiter

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    role: Literal["student", "teacher"]
    grade_level: int = Field(default=6, ge=5, le=8)
    join_code: str | None = Field(default=None, max_length=24)
    invite_code: str | None = Field(default=None, max_length=64)
    school_name: str = Field(default="", max_length=160)
    preferred_language: Literal["en", "hi", "mr"] = "en"


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class PreferencesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    preferred_language: Literal["en", "hi", "mr"] | None = None
    grade_level: int | None = Field(default=None, ge=5, le=8)


class UserOut(BaseModel):
    id: int
    email: str
    display_name: str
    role: str
    preferred_language: str
    is_demo: bool
    grade_level: int | None = None
    consent_status: str | None = None
    school_name: str | None = None


class AuthOut(BaseModel):
    token: str
    user: UserOut


def _serialize_user(db: Session, user: User) -> UserOut:
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == user.id))
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        preferred_language=user.preferred_language,
        is_demo=user.is_demo,
        grade_level=sp.grade_level if sp else None,
        consent_status=sp.consent_status if sp else None,
        school_name=tp.school_name if tp else None,
    )


def _issue_session(request: Request, response: Response, db: Session, user: User) -> str:
    cfg: Settings = request.app.state.settings
    secret_key: str = request.app.state.auth_secret_key
    jti = uuid.uuid4().hex
    token, expires_at = create_access_token(
        user_id=user.id,
        role=user.role,
        jti=jti,
        secret_key=secret_key,
        ttl_minutes=cfg.auth_token_ttl_minutes,
    )
    db.add(AuthSession(user_id=user.id, token_jti=jti, expires_at=expires_at))
    db.commit()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=(cfg.app_env == "production"),
        max_age=cfg.auth_token_ttl_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=generate_csrf_token(),
        httponly=False,
        samesite="lax",
        secure=(cfg.app_env == "production"),
        max_age=cfg.auth_token_ttl_minutes * 60,
        path="/",
    )
    return token


@router.get("/demo-accounts")
async def list_demo_accounts(request: Request) -> list[dict[str, str]]:
    """Return clearly labelled synthetic demo account metadata for non-production login."""
    cfg: Settings = request.app.state.settings
    if cfg.app_env == "production" or not cfg.seed_demo_data:
        return []
    return [
        {
            "role": "student",
            "label": "Student Demo (Class 6, Synthetic)",
            "email": "student.demo@roottrace.local",
        },
        {
            "role": "teacher",
            "label": "Teacher Demo (Class 6A, Synthetic)",
            "email": "teacher.demo@roottrace.local",
        },
        {
            "role": "admin",
            "label": "Admin Demo (Graph Review)",
            "email": "admin.demo@roottrace.local",
        },
    ]


@router.post("/register", response_model=AuthOut, status_code=201)
async def register(
    request: Request,
    response: Response,
    body: RegisterIn,
    db: Session = Depends(get_db),  # noqa: B008
) -> AuthOut:
    limiter: DatabaseRateLimiter = request.app.state.register_limiter
    client_ip = request.client.host if request.client else "unknown"
    if not limiter.allow(f"reg:ip:{client_ip}"):
        raise ApiError(429, "rate_limited", "Too many authentication requests. Please wait.")
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ApiError(422, "validation_failed", "Please provide a valid email address.")
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise ApiError(409, "conflict", "An account with this email already exists.")

    invite_row: TeacherInvite | None = None
    if body.role == "teacher":
        raw_invite = (body.invite_code or "").strip()
        if not raw_invite:
            raise ApiError(
                403,
                "teacher_invite_required",
                "Teacher registration requires a valid administrator-issued invitation code.",
            )
        invite_row = db.scalar(
            select(TeacherInvite).where(TeacherInvite.code_hash == hash_invite_code(raw_invite))
        )
        now = datetime.now(UTC)
        exp = (
            invite_row.expires_at.replace(tzinfo=UTC)
            if invite_row and invite_row.expires_at.tzinfo is None
            else (invite_row.expires_at if invite_row else now)
        )
        if invite_row is None or invite_row.used_at is not None or exp <= now:
            raise ApiError(
                403,
                "invalid_invite",
                "The teacher invitation code is invalid, already used, or expired.",
            )
        if invite_row.email_hint and invite_row.email_hint != email:
            raise ApiError(
                403,
                "invalid_invite",
                "This teacher invitation code is assigned to a different email address.",
            )

    user = User(
        email=email,
        password_hash=hash_password(body.password),
        display_name=body.display_name.strip(),
        role=body.role,
        preferred_language=body.preferred_language,
        is_demo=False,
    )
    db.add(user)
    db.flush()

    if body.role == "student":
        db.add(
            StudentProfile(
                user_id=user.id,
                grade_level=body.grade_level,
                consent_status="parental_consent_pending",
            )
        )
        db.add(
            ConsentRecord(
                student_id=user.id,
                consent_type="verifiable_parental_consent",
                status="pending",
                notes="External verifiable parental consent required before real-school rollout.",
            )
        )
        db.add(
            LearningGoal(
                student_id=user.id,
                period="daily",
                target_count=3,
                label="Practise 3 questions today",
            )
        )
        if body.join_code:
            classroom = db.scalar(
                select(Classroom).where(Classroom.join_code == body.join_code.strip().upper())
            )
            if classroom is not None:
                db.add(ClassMembership(class_id=classroom.id, student_id=user.id, status="active"))
    else:
        resolved_school = body.school_name.strip() or (
            invite_row.school_name if invite_row and invite_row.school_name else "Verified School"
        )
        db.add(
            TeacherProfile(
                user_id=user.id,
                school_name=resolved_school,
            )
        )
        if invite_row is not None:
            invite_row.used_by_user_id = user.id
            invite_row.used_at = datetime.now(UTC)

    token = _issue_session(request, response, db, user)
    return AuthOut(token=token, user=_serialize_user(db, user))


@router.post("/login", response_model=AuthOut)
async def login(
    request: Request,
    response: Response,
    body: LoginIn,
    db: Session = Depends(get_db),  # noqa: B008
) -> AuthOut:
    ip_limiter: DatabaseRateLimiter = request.app.state.auth_limiter
    acct_limiter: DatabaseRateLimiter = request.app.state.auth_account_limiter
    client_ip = request.client.host if request.client else "unknown"
    email = body.email.strip().lower()
    if not ip_limiter.allow(f"login:ip:{client_ip}") or not acct_limiter.allow(
        f"login:acct:{hash_identifier(email)}"
    ):
        raise ApiError(429, "rate_limited", "Too many authentication requests. Please wait.")
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise ApiError(401, "invalid_credentials", "Invalid email or password.")
    token = _issue_session(request, response, db, user)
    return AuthOut(token=token, user=_serialize_user(db, user))


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, bool]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
    if token:
        from backend.app.auth.security import decode_access_token

        claims = decode_access_token(token, request.app.state.auth_secret_key)
        if claims and isinstance(claims.get("jti"), str):
            sess = db.scalar(select(AuthSession).where(AuthSession.token_jti == claims["jti"]))
            if sess is not None:
                sess.revoked_at = datetime.now(UTC)
                db.commit()
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def get_me(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> UserOut:
    return _serialize_user(db, user)


@router.patch("/preferences", response_model=UserOut)
async def update_preferences(
    body: PreferencesIn,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> UserOut:
    if body.display_name is not None:
        user.display_name = body.display_name.strip()
    if body.preferred_language is not None:
        user.preferred_language = body.preferred_language
    if body.grade_level is not None and user.role == "student":
        sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if sp is not None:
            sp.grade_level = body.grade_level
    db.commit()
    return _serialize_user(db, user)
