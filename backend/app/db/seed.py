from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.auth.security import hash_password
from backend.app.content.loader import ContentBundle
from backend.app.db.models import (
    AchievementRecord,
    Assignment,
    ClassMembership,
    Classroom,
    Concept,
    ConceptEdge,
    ConsentRecord,
    DiagnosisResult,
    EvidenceRecord,
    ExerciseAttempt,
    LearningGoal,
    LearningProgress,
    MathTopic,
    MisconceptionPattern,
    PracticeExercise,
    Question,
    QuestionOption,
    StudentAttempt,
    StudentExplanation,
    StudentProfile,
    TeacherFeedback,
    TeacherProfile,
    User,
)
from backend.app.engine.multi_diagnosis import diagnose_catalog_question


def _upsert_topic(db: Session, spec: dict[str, Any]) -> MathTopic:
    existing = db.scalar(select(MathTopic).where(MathTopic.slug == spec["slug"]))
    if existing:
        return existing
    topic = MathTopic(
        slug=spec["slug"],
        title=spec["title"],
        grade_level=int(spec["grade_level"]),
        description=spec.get("description", ""),
        curriculum_status="draft_awaiting_review",
        visual_model_key=spec.get("visual_model_key"),
        display_order=int(spec.get("display_order", 0)),
    )
    db.add(topic)
    db.flush()
    return topic


def seed_content(db: Session, bundle: ContentBundle, catalog_dir: Path) -> None:
    """Idempotently seed legacy D01-D06 content plus the Classes 5-8 catalog."""
    catalog_file = catalog_dir / "catalog.json"
    catalog: dict[str, Any] = {}
    if catalog_file.is_file():
        catalog = json.loads(catalog_file.read_text(encoding="utf-8"))

    topics_by_slug: dict[str, MathTopic] = {}
    for t_spec in catalog.get("topics", []):
        t = _upsert_topic(db, t_spec)
        topics_by_slug[t.slug] = t

    if "c5-fractions" not in topics_by_slug:
        topics_by_slug["c5-fractions"] = _upsert_topic(
            db,
            {
                "slug": "c5-fractions",
                "title": "Fractions",
                "grade_level": 5,
                "description": "Equal parts, unit fractions, and visual fraction meaning.",
                "visual_model_key": "fractions",
                "display_order": 1,
            },
        )
    if "c6-fractions" not in topics_by_slug:
        topics_by_slug["c6-fractions"] = _upsert_topic(
            db,
            {
                "slug": "c6-fractions",
                "title": "Fractions",
                "grade_level": 6,
                "description": "Comparing unlike fractions, equivalence, and addition.",
                "visual_model_key": "fractions",
                "display_order": 6,
            },
        )

    concepts_by_code: dict[str, Concept] = {}
    for c_id, c_obj in bundle.concepts.items():
        existing = db.scalar(select(Concept).where(Concept.code == c_id))
        if existing is None:
            topic = (
                topics_by_slug["c5-fractions"]
                if c_id in {"F1", "F2"}
                else topics_by_slug["c6-fractions"]
            )
            existing = Concept(
                code=c_id,
                topic_id=topic.id,
                name=c_obj.name,
                description=c_obj.name,
                grade_level=5 if c_id in {"F1", "F2"} else 6,
                status="draft",
            )
            db.add(existing)
            db.flush()
        concepts_by_code[c_id] = existing

    for c_spec in catalog.get("concepts", []):
        code = c_spec["code"]
        existing = db.scalar(select(Concept).where(Concept.code == code))
        opt_topic = topics_by_slug.get(c_spec["topic_slug"])
        if existing is None:
            existing = Concept(
                code=code,
                topic_id=opt_topic.id if opt_topic else None,
                name=c_spec["name"],
                description=c_spec.get("description", c_spec["name"]),
                grade_level=int(c_spec.get("grade_level", 6)),
                status="draft",
            )
            db.add(existing)
            db.flush()
        concepts_by_code[code] = existing

    all_edges: list[tuple[str, str, str]] = [
        (e.from_concept, e.to_concept, e.rationale) for e in bundle.edges
    ] + [
        (e["from"], e["to"], e.get("rationale", "draft rationale, not reviewed."))
        for e in catalog.get("edges", [])
    ]
    for src_code, dst_code, rationale in all_edges:
        src = concepts_by_code.get(src_code)
        dst = concepts_by_code.get(dst_code)
        if src is None or dst is None:
            continue
        exists = db.scalar(
            select(ConceptEdge).where(
                ConceptEdge.from_concept_id == src.id, ConceptEdge.to_concept_id == dst.id
            )
        )
        if exists is None:
            db.add(
                ConceptEdge(
                    from_concept_id=src.id,
                    to_concept_id=dst.id,
                    rationale=rationale,
                    status="draft",
                )
            )
    db.flush()

    # Legacy misconceptions M01-M06
    for mid, m in bundle.misconceptions.items():
        if db.scalar(select(MisconceptionPattern).where(MisconceptionPattern.code == mid)):
            continue
        topic = (
            topics_by_slug["c5-fractions"]
            if m.item_id in {"D01", "D05"}
            else topics_by_slug["c6-fractions"]
        )
        db.add(
            MisconceptionPattern(
                code=mid,
                topic_id=topic.id,
                observed_concept_code=m.observed_concept,
                suspected_gap_code=m.suspected_gap,
                name=m.name,
                statement=m.statement,
                student_message=m.student_message,
                teacher_note=m.teacher_note,
                cue_patterns_json=[c.model_dump() for c in m.cues],
                recommended_exercise_code=m.exercise_id,
                recommended_visual_key="fractions",
                status="draft",
            )
        )

    for m_spec in catalog.get("misconceptions", []):
        existing_pat = db.scalar(
            select(MisconceptionPattern).where(MisconceptionPattern.code == m_spec["code"])
        )
        if existing_pat is not None:
            # Keep draft status untouched while syncing refined cue regexes.
            if existing_pat.status == "draft":
                existing_pat.cue_patterns_json = m_spec.get("cues", [])
            continue
        m_topic = topics_by_slug.get(m_spec["topic_slug"])
        db.add(
            MisconceptionPattern(
                code=m_spec["code"],
                topic_id=m_topic.id if m_topic else None,
                observed_concept_code=m_spec["observed_concept_code"],
                suspected_gap_code=m_spec["suspected_gap_code"],
                name=m_spec["name"],
                statement=m_spec["statement"],
                student_message=m_spec["student_message"],
                teacher_note=m_spec.get("teacher_note", ""),
                cue_patterns_json=m_spec.get("cues", []),
                recommended_exercise_code=m_spec.get("recommended_exercise_code"),
                recommended_visual_key=m_spec.get("recommended_visual_key"),
                status="draft",
            )
        )
    db.flush()

    # Legacy exercises E01-E06
    for eid, ex in bundle.exercises.items():
        if db.scalar(select(PracticeExercise).where(PracticeExercise.code == eid)):
            continue
        m_obj = bundle.misconceptions.get(ex.misconception_id)
        topic = (
            topics_by_slug["c5-fractions"]
            if m_obj and m_obj.item_id in {"D01", "D05"}
            else topics_by_slug["c6-fractions"]
        )
        db.add(
            PracticeExercise(
                code=eid,
                topic_id=topic.id,
                misconception_code=ex.misconception_id,
                title=ex.title,
                prompt=ex.prompt,
                options_json=[o.model_dump() for o in ex.options],
                check_expr=ex.check,
                hint=ex.hint,
                explanation=ex.explanation,
                visual_model_key="fractions",
                visual_config_json=ex.visual.model_dump() if ex.visual else None,
                status="draft",
            )
        )

    for ex_spec in catalog.get("exercises", []):
        if db.scalar(select(PracticeExercise).where(PracticeExercise.code == ex_spec["code"])):
            continue
        ex_topic = topics_by_slug.get(ex_spec["topic_slug"])
        if ex_topic is None:
            continue
        db.add(
            PracticeExercise(
                code=ex_spec["code"],
                topic_id=ex_topic.id,
                misconception_code=ex_spec.get("misconception_code"),
                title=ex_spec["title"],
                prompt=ex_spec["prompt"],
                options_json=ex_spec["options"],
                check_expr=ex_spec["check_expr"],
                hint=ex_spec["hint"],
                explanation=ex_spec["explanation"],
                visual_model_key=ex_spec.get("visual_model_key"),
                visual_config_json=ex_spec.get("visual_config"),
                status="draft",
            )
        )
    db.flush()

    # Legacy items D01-D06
    for iid, item in bundle.items.items():
        if db.scalar(select(Question).where(Question.code == iid)):
            continue
        topic = (
            topics_by_slug["c5-fractions"]
            if iid in {"D01", "D05"}
            else topics_by_slug["c6-fractions"]
        )
        concept = concepts_by_code.get(item.observed_concept)
        correct_key = bundle.item_correct_option[iid]
        q = Question(
            code=iid,
            topic_id=topic.id,
            concept_id=concept.id if concept else None,
            grade_level=5 if iid in {"D01", "D05"} else 6,
            difficulty="easy" if iid in {"D01", "D03", "D05"} else "medium",
            stem=item.stem,
            question_type="mcq",
            check_expr=item.check,
            expected_reasoning=(
                "Explain which fraction rule or equal-part comparison supports your choice."
            ),
            solution_explanation=(
                "Check exact fraction size or equal-part representation "
                "using the Fractions Visualizer."
            ),
            hint=(
                "Use the interactive Fractions Visualizer to compare equal parts of the same whole."
            ),
            reasoning_options_json=[ro.model_dump() for ro in item.reasoning_options],
            visual_model_key="fractions",
            visual_config_json=item.visual.model_dump() if item.visual else None,
            related_question_codes_json=[k for k in bundle.items if k != iid][:2],
            source="curated_mvp",
            status="draft",
        )
        db.add(q)
        db.flush()
        for opt in item.options:
            db.add(
                QuestionOption(
                    question_id=q.id,
                    option_key=opt.id,
                    label=opt.label,
                    value=opt.value,
                    text=opt.text,
                    visual_config_json=opt.visual.model_dump() if opt.visual else None,
                    is_correct=(opt.id == correct_key),
                    misconception_code=opt.maps_to,
                )
            )

    for q_spec in catalog.get("questions", []):
        if db.scalar(select(Question).where(Question.code == q_spec["code"])):
            continue
        q_topic = topics_by_slug.get(q_spec["topic_slug"])
        if q_topic is None:
            continue
        concept = concepts_by_code.get(q_spec.get("concept_code", ""))
        q = Question(
            code=q_spec["code"],
            topic_id=q_topic.id,
            concept_id=concept.id if concept else None,
            grade_level=int(q_spec["grade_level"]),
            difficulty=q_spec.get("difficulty", "medium"),
            stem=q_spec["stem"],
            question_type=q_spec.get("question_type", "mcq"),
            check_expr=q_spec["check_expr"],
            expected_reasoning=q_spec.get("expected_reasoning", ""),
            solution_explanation=q_spec.get("solution_explanation", ""),
            hint=q_spec.get("hint", ""),
            reasoning_options_json=q_spec.get("reasoning_options", []),
            visual_model_key=q_spec.get("visual_model_key"),
            visual_config_json=q_spec.get("visual_config"),
            related_question_codes_json=q_spec.get("related_question_codes", []),
            source="curated",
            status="draft",
        )
        db.add(q)
        db.flush()
        for opt in q_spec["options"]:
            db.add(
                QuestionOption(
                    question_id=q.id,
                    option_key=opt["key"],
                    label=opt["label"],
                    value=opt.get("value"),
                    text=opt.get("text"),
                    visual_config_json=opt.get("visual_config"),
                    is_correct=bool(opt["is_correct"]),
                    misconception_code=opt.get("misconception_code"),
                )
            )

    db.commit()


def seed_demo_users_and_activity(db: Session, bundle: ContentBundle) -> None:
    """Seed clearly labelled synthetic demo accounts and engine-computed demo history."""
    if db.scalar(select(User).where(User.email == "teacher.demo@roottrace.local")):
        return

    teacher = User(
        email="teacher.demo@roottrace.local",
        password_hash=hash_password("TeacherDemo!2026"),
        display_name="Ms. Priya Demo (Synthetic)",
        role="teacher",
        preferred_language="en",
        is_demo=True,
    )
    student1 = User(
        email="student.demo@roottrace.local",
        password_hash=hash_password("StudentDemo!2026"),
        display_name="Ananya Demo (Synthetic)",
        role="student",
        preferred_language="en",
        is_demo=True,
    )
    student2 = User(
        email="arjun.demo@roottrace.local",
        password_hash=hash_password("StudentDemo!2026"),
        display_name="Arjun Demo (Synthetic)",
        role="student",
        preferred_language="en",
        is_demo=True,
    )
    admin = User(
        email="admin.demo@roottrace.local",
        password_hash=hash_password("AdminDemo!2026"),
        display_name="RootTrace Demo Admin",
        role="admin",
        preferred_language="en",
        is_demo=True,
    )
    db.add_all([teacher, student1, student2, admin])
    db.flush()

    db.add(
        TeacherProfile(
            user_id=teacher.id,
            school_name="Synthetic Demo School",
            subject_focus="Mathematics (Classes 5-8)",
        )
    )
    db.add(
        StudentProfile(
            user_id=student1.id,
            grade_level=6,
            consent_status="demo_synthetic",
            daily_goal_questions=3,
            weekly_goal_questions=15,
        )
    )
    db.add(
        StudentProfile(
            user_id=student2.id,
            grade_level=6,
            consent_status="demo_synthetic",
            daily_goal_questions=3,
            weekly_goal_questions=12,
        )
    )
    db.add(
        ConsentRecord(
            student_id=student1.id,
            consent_type="demo_synthetic",
            status="granted",
            notes="Synthetic demo account only.",
        )
    )
    db.add(
        ConsentRecord(
            student_id=student2.id,
            consent_type="demo_synthetic",
            status="granted",
            notes="Synthetic demo account only.",
        )
    )

    demo_class = Classroom(
        name="Class 6A — Fractions & Number Sense (Demo)",
        grade_level=6,
        join_code="6A-DEMO",
        teacher_id=teacher.id,
        academic_year="2026-27",
        description=(
            "Synthetic demo classroom with sample assignments and evidence-backed attempts."
        ),
        is_demo=True,
    )
    db.add(demo_class)
    db.flush()

    db.add_all(
        [
            ClassMembership(class_id=demo_class.id, student_id=student1.id, status="active"),
            ClassMembership(class_id=demo_class.id, student_id=student2.id, status="active"),
        ]
    )

    frac_topic = db.scalar(select(MathTopic).where(MathTopic.slug == "c6-fractions"))
    assignment = Assignment(
        class_id=demo_class.id,
        teacher_id=teacher.id,
        topic_id=frac_topic.id if frac_topic else None,
        title="Weekly Fractions Check-In (Demo)",
        instructions="Answer each question and add one sentence explaining your thinking.",
        difficulty="medium",
        question_codes_json=["D01", "D02", "D06", "DEC-5-02"],
    )
    db.add(assignment)
    db.flush()

    # Goals & starter badge
    db.add_all(
        [
            LearningGoal(
                student_id=student1.id,
                period="daily",
                target_count=3,
                label="Practise 3 questions today",
            ),
            LearningGoal(
                student_id=student1.id,
                period="weekly",
                target_count=12,
                label="Explain reasoning on 12 questions this week",
            ),
            AchievementRecord(
                student_id=student1.id,
                badge_code="first_explanation",
                title="Thinking Explained",
                description="Submitted a written reasoning explanation for diagnosis.",
            ),
        ]
    )

    # Seed realistic synthetic attempts computed via the real engine
    demo_runs: list[tuple[User, str, str, str | None]] = [
        (student1, "D01", "A", "1/8 is greater because 8 is greater than 4."),
        (student1, "D02", "B", "2/5 is 16/40 and 3/8 is 15/40 so 2/5 is greater."),
        (student1, "DEC-5-02", "B", "0.38 is bigger because 38 is greater than 4."),
        (student1, "INT-6-01", "A", "Start at -3 and hop 5 right on the number line to get 2."),
        (student2, "D01", "A", None),  # tentative choice-only pattern!
        (student2, "D06", "A", "Adding 1 to both the top and the bottom keeps the fraction equal."),
        (student2, "EQN-7-01", "B", "I added 3 to 11 to solve for x."),
    ]
    first_diag_id: int | None = None
    first_ev_id: int | None = None
    for user, q_code, opt_key, expl in demo_runs:
        q = db.scalar(select(Question).where(Question.code == q_code))
        if q is None:
            continue
        res = diagnose_catalog_question(
            db=db,
            bundle=bundle,
            question=q,
            selected_option_key=opt_key,
            submitted_value=None,
            explanation=expl,
            reasoning_option_id=None,
        )
        attempt = StudentAttempt(
            student_id=user.id,
            question_id=q.id,
            assignment_id=assignment.id if q_code in {"D01", "D02", "D06", "DEC-5-02"} else None,
            selected_option_key=opt_key,
            is_correct=res.is_correct,
            diagnosis_outcome=res.outcome,
            confidence_label=res.confidence_label,
        )
        db.add(attempt)
        db.flush()
        db.add(
            StudentExplanation(
                attempt_id=attempt.id,
                input_mode="text" if expl else "none",
                redacted_text=res.redacted_text,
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
        for f in res.findings:
            ev = EvidenceRecord(
                diagnosis_result_id=diag.id,
                misconception_code=f.misconception_code,
                source=f.source,
                quote=f.quote,
                span_start=f.span_start,
                span_end=f.span_end,
                strength=f.strength,
                is_negated=False,
            )
            db.add(ev)
            db.flush()
            if first_ev_id is None and user.id == student1.id:
                first_ev_id = ev.id
                first_diag_id = diag.id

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

    # One completed exercise for Ananya
    ex1 = db.scalar(select(PracticeExercise).where(PracticeExercise.code == "E01"))
    if ex1 is not None:
        db.add(
            ExerciseAttempt(
                student_id=student1.id,
                exercise_id=ex1.id,
                diagnosis_result_id=first_diag_id,
                attempt_number=1,
                selected_option_key="A",
                is_correct=True,
                hint_shown=False,
            )
        )
        lp_f5 = db.scalar(
            select(LearningProgress).where(
                LearningProgress.student_id == student1.id,
                LearningProgress.topic_id == ex1.topic_id,
            )
        )
        if lp_f5 is not None:
            lp_f5.exercises_completed += 1

    if first_diag_id is not None:
        db.add(
            TeacherFeedback(
                teacher_id=teacher.id,
                student_id=student1.id,
                diagnosis_result_id=first_diag_id,
                evidence_record_id=first_ev_id,
                verdict="useful",
                comment=(
                    "Quoted phrase clearly highlights whole-number denominator comparison. "
                    "Follow up with pizza-slice visual."
                ),
            )
        )

    db.commit()
