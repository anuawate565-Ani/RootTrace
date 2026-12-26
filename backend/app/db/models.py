from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    preferred_language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("role IN ('student', 'teacher', 'admin')", name="ck_users_role"),
        CheckConstraint("preferred_language IN ('en', 'hi', 'mr')", name="ck_users_lang"),
    )

    student_profile: Mapped[StudentProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    teacher_profile: Mapped[TeacherProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    token_jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    grade_level: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    consent_status: Mapped[str] = mapped_column(
        String(40), default="parental_consent_pending", nullable=False
    )
    daily_goal_questions: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    weekly_goal_questions: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("grade_level BETWEEN 5 AND 8", name="ck_student_grade"),
        CheckConstraint(
            "consent_status IN "
            "('demo_synthetic', 'parental_consent_pending', 'active', 'withdrawn')",
            name="ck_student_consent",
        ),
    )

    user: Mapped[User] = relationship(back_populates="student_profile")


class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    school_name: Mapped[str] = mapped_column(String(160), default="Demo School", nullable=False)
    subject_focus: Mapped[str] = mapped_column(String(120), default="Mathematics", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="teacher_profile")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    consent_type: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), default="2026.12-draft", nullable=False)
    notes: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("status IN ('granted', 'pending', 'withdrawn')", name="ck_consent_status"),
    )


class Classroom(Base):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False)
    join_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    academic_year: Mapped[str] = mapped_column(String(20), default="2026-27", nullable=False)
    description: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (CheckConstraint("grade_level BETWEEN 5 AND 8", name="ck_class_grade"),)


class ClassMembership(Base):
    __tablename__ = "class_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("class_id", "student_id", name="uq_class_student"),
        CheckConstraint(
            "status IN ('pending', 'active', 'removed', 'declined')",
            name="ck_membership_status",
        ),
    )


class TeacherInvite(Base):
    __tablename__ = "teacher_invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email_hint: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    school_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    used_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class RateLimitBucket(Base):
    __tablename__ = "rate_limit_buckets"

    key: Mapped[str] = mapped_column(String(160), primary_key=True)
    window_start: Mapped[int] = mapped_column(Integer, nullable=False)
    count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class MathTopic(Base):
    __tablename__ = "math_topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    grade_level: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    curriculum_status: Mapped[str] = mapped_column(
        String(40), default="draft_awaiting_review", nullable=False
    )
    visual_model_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    __table_args__ = (CheckConstraint("grade_level BETWEEN 5 AND 8", name="ck_topic_grade"),)


class Concept(Base):
    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("math_topics.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    grade_level: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)


class ConceptEdge(Base):
    __tablename__ = "concept_edges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    from_concept_id: Mapped[int] = mapped_column(
        ForeignKey("concepts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    to_concept_id: Mapped[int] = mapped_column(
        ForeignKey("concepts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rationale: Mapped[str] = mapped_column(
        Text, default="draft rationale, not reviewed.", nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    reviewer_1: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewer_1_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewer_2: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewer_2_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_on: Mapped[date | None] = mapped_column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint("from_concept_id", "to_concept_id", name="uq_concept_edge"),
        CheckConstraint("status IN ('draft', 'approved', 'rejected')", name="ck_edge_status"),
    )


class MisconceptionPattern(Base):
    __tablename__ = "misconception_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("math_topics.id", ondelete="SET NULL"), index=True, nullable=True
    )
    observed_concept_code: Mapped[str] = mapped_column(String(32), nullable=False)
    suspected_gap_code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    student_message: Mapped[str] = mapped_column(Text, nullable=False)
    teacher_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    cue_patterns_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    recommended_exercise_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    recommended_visual_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("math_topics.id", ondelete="CASCADE"), index=True, nullable=False
    )
    concept_id: Mapped[int | None] = mapped_column(
        ForeignKey("concepts.id", ondelete="SET NULL"), index=True, nullable=True
    )
    grade_level: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(16), default="mcq", nullable=False)
    check_expr: Mapped[str] = mapped_column(String(200), nullable=False)
    expected_reasoning: Mapped[str] = mapped_column(Text, default="", nullable=False)
    solution_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    hint: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reasoning_options_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    visual_model_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    visual_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    related_question_codes_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    source: Mapped[str] = mapped_column(String(24), default="curated", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="ck_question_diff"),
        CheckConstraint("question_type IN ('mcq', 'numeric')", name="ck_question_type"),
    )

    options: Mapped[list[QuestionOption]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="QuestionOption.option_key",
    )


class QuestionOption(Base):
    __tablename__ = "question_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    option_key: Mapped[str] = mapped_column(String(8), nullable=False)
    label: Mapped[str] = mapped_column(String(240), nullable=False)
    value: Mapped[str | None] = mapped_column(String(64), nullable=True)
    text: Mapped[str | None] = mapped_column(String(240), nullable=True)
    visual_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    misconception_code: Mapped[str | None] = mapped_column(String(32), nullable=True)

    __table_args__ = (UniqueConstraint("question_id", "option_key", name="uq_question_option_key"),)

    question: Mapped[Question] = relationship(back_populates="options")


class PracticeExercise(Base):
    __tablename__ = "practice_exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("math_topics.id", ondelete="CASCADE"), index=True, nullable=False
    )
    misconception_code: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    check_expr: Mapped[str] = mapped_column(String(200), nullable=False)
    hint: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    visual_model_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    visual_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("math_topics.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    question_codes_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class StudentAttempt(Base):
    __tablename__ = "student_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assignment_id: Mapped[int | None] = mapped_column(
        ForeignKey("assignments.id", ondelete="SET NULL"), index=True, nullable=True
    )
    selected_option_key: Mapped[str | None] = mapped_column(String(8), nullable=True)
    submitted_value: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    diagnosis_outcome: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    confidence_label: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )

    __table_args__ = (Index("ix_attempts_student_created", "student_id", "created_at"),)


class StudentExplanation(Base):
    __tablename__ = "student_explanations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("student_attempts.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    input_mode: Mapped[str] = mapped_column(String(24), default="none", nullable=False)
    reasoning_option_id: Mapped[str | None] = mapped_column(String(48), nullable=True)
    # Always NULL on safety_stop
    redacted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    redaction_categories_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    language_status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DiagnosisResult(Base):
    __tablename__ = "diagnosis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("student_attempts.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    mode: Mapped[str] = mapped_column(String(24), default="rules_only", nullable=False)
    possible_misconception_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    suspected_gap_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    recommended_concept_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    recommended_exercise_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    recommended_visual_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    trace_status: Mapped[str] = mapped_column(
        String(24), default="no_reviewed_path", nullable=False
    )
    trace_steps_json: Mapped[list[dict[str, str]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    pattern_checks_json: Mapped[list[dict[str, str]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    not_confirmed_json: Mapped[list[dict[str, str]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    notices_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    summary_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_partially_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    diagnosis_result_id: Mapped[int] = mapped_column(
        ForeignKey("diagnosis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    misconception_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    span_start: Mapped[int] = mapped_column(Integer, nullable=False)
    span_end: Mapped[int] = mapped_column(Integer, nullable=False)
    strength: Mapped[str] = mapped_column(String(32), nullable=False)
    is_negated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ExerciseAttempt(Base):
    __tablename__ = "exercise_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("practice_exercises.id", ondelete="CASCADE"), index=True, nullable=False
    )
    diagnosis_result_id: Mapped[int | None] = mapped_column(
        ForeignKey("diagnosis_results.id", ondelete="SET NULL"), nullable=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_option_key: Mapped[str] = mapped_column(String(8), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    hint_shown: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("math_topics.id", ondelete="CASCADE"), index=True, nullable=False
    )
    questions_attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    questions_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    exercises_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    evidence_findings_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_question_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("student_id", "topic_id", name="uq_student_topic"),)


class TeacherFeedback(Base):
    __tablename__ = "teacher_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    diagnosis_result_id: Mapped[int | None] = mapped_column(
        ForeignKey("diagnosis_results.id", ondelete="CASCADE"), nullable=True
    )
    evidence_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("evidence_records.id", ondelete="SET NULL"), nullable=True
    )
    concept_edge_id: Mapped[int | None] = mapped_column(
        ForeignKey("concept_edges.id", ondelete="SET NULL"), nullable=True
    )
    verdict: Mapped[str] = mapped_column(String(24), nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "verdict IN ('useful', 'incorrect', 'needs_review', 'flag_relationship')",
            name="ck_feedback_verdict",
        ),
    )


class LearningGoal(Base):
    __tablename__ = "learning_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    period: Mapped[str] = mapped_column(String(16), nullable=False)
    target_count: Mapped[int] = mapped_column(Integer, nullable=False)
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("math_topics.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (CheckConstraint("period IN ('daily', 'weekly')", name="ck_goal_period"),)


class AchievementRecord(Base):
    __tablename__ = "achievement_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    badge_code: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (UniqueConstraint("student_id", "badge_code", name="uq_student_badge"),)
