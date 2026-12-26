from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_platform_client(tmp_path: Path, safety_terms: list[str] | None = None) -> TestClient:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text("<!doctype html><html></html>", encoding="utf-8")

    content_dir = tmp_path / "content"
    reviews_dir = tmp_path / "reviews"
    shutil.copytree(_REPO_ROOT / "content", content_dir)
    shutil.copytree(_REPO_ROOT / "docs" / "REVIEWS", reviews_dir)
    if safety_terms is not None:
        import json

        (content_dir / "safety" / "terms.json").write_text(
            json.dumps({"status": "fixture", "note": "test fixture", "terms": safety_terms}),
            encoding="utf-8",
        )

    db_path = tmp_path / "platform.db"
    settings = Settings(
        frontend_dist_dir=dist_dir,
        content_dir=content_dir,
        reviews_dir=reviews_dir,
        catalog_dir=content_dir / "catalog",
        database_url=f"sqlite:///{db_path.as_posix()}",
        auth_secret_key="test-secret-key-for-unit-tests-only",
        seed_demo_data=True,
    )
    return TestClient(create_app(settings))


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_catalog_covers_grades_5_to_8_all_draft(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path)
    topics = client.get("/api/v1/catalog/topics").json()
    assert len(topics) == 26
    assert {t["grade_level"] for t in topics} == {5, 6, 7, 8}
    assert all(t["curriculum_status"] == "draft_awaiting_review" for t in topics)

    questions = client.get("/api/v1/catalog/questions").json()
    assert len(questions) >= 48
    assert all(q["status"] == "draft" for q in questions)

    concepts = client.get("/api/v1/catalog/concepts").json()
    assert all(e["status"] == "draft" for e in concepts["edges"])


def test_auth_rbac_and_teacher_class_isolation(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path)

    # Unauthenticated protected calls fail 401
    assert client.get("/api/v1/student/dashboard").status_code == 401
    assert client.get("/api/v1/teacher/overview").status_code == 401

    # Demo student login works; cannot access teacher routes (403)
    student_headers = _login(client, "student.demo@roottrace.local", "StudentDemo!2026")
    assert client.get("/api/v1/student/dashboard", headers=student_headers).status_code == 200
    assert client.get("/api/v1/teacher/overview", headers=student_headers).status_code == 403

    # Public teacher self-registration WITHOUT an admin invite must be blocked (403)
    blocked_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "uninvited.teacher@school.local",
            "password": "StrongPassword!1",
            "display_name": "Uninvited Teacher",
            "role": "teacher",
            "school_name": "Unknown School",
        },
    )
    assert blocked_reg.status_code == 403
    assert blocked_reg.json()["error"]["code"] == "teacher_invite_required"

    # Admin registration is strictly rejected (422)
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "wannabe.admin@school.local",
                "password": "StrongPassword!1",
                "display_name": "Fake Admin",
                "role": "admin",
            },
        ).status_code
        == 422
    )

    # Admin issues single-use invite; student/teacher cannot issue invites (403)
    assert (
        client.post("/api/v1/admin/teacher-invites", headers=student_headers, json={}).status_code
        == 403
    )
    admin_headers = _login(client, "admin.demo@roottrace.local", "AdminDemo!2026")
    inv_resp = client.post(
        "/api/v1/admin/teacher-invites",
        headers=admin_headers,
        json={"email_hint": "other.teacher@school.local", "school_name": "Other School"},
    )
    assert inv_resp.status_code == 201
    invite_code = inv_resp.json()["invite_code"]

    # Wrong email against email-restricted invite fails (403)
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrong.email@school.local",
                "password": "StrongPassword!1",
                "display_name": "Wrong Email",
                "role": "teacher",
                "invite_code": invite_code,
            },
        ).status_code
        == 403
    )

    # Valid invite registers second teacher; reusing it fails (403)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other.teacher@school.local",
            "password": "StrongPassword!1",
            "display_name": "Other Teacher",
            "role": "teacher",
            "invite_code": invite_code,
            "school_name": "Other School",
        },
    )
    assert reg.status_code == 201
    other_headers = {"Authorization": f"Bearer {reg.json()['token']}"}
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "replay.teacher@school.local",
                "password": "StrongPassword!1",
                "display_name": "Replay",
                "role": "teacher",
                "invite_code": invite_code,
            },
        ).status_code
        == 403
    )

    demo_teacher_headers = _login(client, "teacher.demo@roottrace.local", "TeacherDemo!2026")
    demo_classes = client.get("/api/v1/teacher/classes", headers=demo_teacher_headers).json()
    demo_class_id = demo_classes[0]["id"]

    assert (
        client.get(
            f"/api/v1/teacher/classes/{demo_class_id}/students", headers=other_headers
        ).status_code
        == 403
    )

    # Logout revokes token
    assert client.post("/api/v1/auth/logout", headers=other_headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=other_headers).status_code == 401


def test_enhanced_diagnosis_outcomes_and_safety_privacy(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path, safety_terms=["fixture_unsafe_word"])
    student_headers = _login(client, "student.demo@roottrace.local", "StudentDemo!2026")

    # 1. Ambiguous explanation
    r_amb = client.post(
        "/api/v1/catalog/questions/DEC-5-02/attempt",
        headers=student_headers,
        json={"selected_option_key": "B", "explanation": "I just guessed randomly"},
    )
    assert r_amb.status_code == 200
    assert r_amb.json()["outcome"] == "ambiguous"
    assert r_amb.json()["findings"] == []

    # 2. Negated misconception using 'cannot'
    r_neg = client.post(
        "/api/v1/catalog/questions/DEC-5-02/attempt",
        headers=student_headers,
        json={
            "selected_option_key": "A",
            "explanation": "More digits cannot make a decimal bigger.",
        },
    )
    assert r_neg.status_code == 200
    assert r_neg.json()["findings"] == []
    assert r_neg.json()["not_confirmed"] == [{"misconception_id": "DEC-M01", "reason": "negated"}]

    # 3. Correct answer with conflicting explanation
    r_conf = client.post(
        "/api/v1/catalog/questions/INT-6-02/attempt",
        headers=student_headers,
        json={
            "selected_option_key": "A",
            "explanation": "I said 7 is greater than 2 even though I picked -2.",
        },
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["outcome"] == "correct_with_conflicting_reasoning"
    assert "explanation_conflicts_with_answer" in r_conf.json()["notices"]

    # 4. Safety stop stores NO redacted_text and hides correctness/findings
    r_safe = client.post(
        "/api/v1/catalog/questions/D01/attempt",
        headers=student_headers,
        json={"selected_option_key": "A", "explanation": "Contains fixture_unsafe_word here"},
    )
    assert r_safe.status_code == 200
    assert r_safe.json()["outcome"] == "safety_stop"
    assert r_safe.json()["is_correct"] is None
    assert r_safe.json()["findings"] == []
    assert r_safe.json()["explanation"]["text"] is None

    # Mistake journal and CSV report never leak safety stop text
    journal = client.get("/api/v1/student/journal", headers=student_headers).json()
    assert all("fixture_unsafe_word" not in str(entry) for entry in journal)
    csv_rep = client.get("/api/v1/reports/student/me?format=csv", headers=student_headers)
    assert csv_rep.status_code == 200
    assert "fixture_unsafe_word" not in csv_rep.text


def test_teacher_workflow_edge_review_and_reports(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path)
    teacher_headers = _login(client, "teacher.demo@roottrace.local", "TeacherDemo!2026")

    # Insights separate evidence-supported vs tentative patterns
    insights = client.get("/api/v1/teacher/insights", headers=teacher_headers).json()
    assert len(insights["evidence_supported_patterns"]) >= 1
    assert any(p["misconception_code"] == "M01" for p in insights["tentative_patterns"])

    # Create class + assignment + draft question generation
    new_cls = client.post(
        "/api/v1/teacher/classes",
        headers=teacher_headers,
        json={"name": "Class 7B", "grade_level": 7},
    )
    assert new_cls.status_code == 201
    cls_id = new_cls.json()["id"]

    asg = client.post(
        "/api/v1/teacher/assignments",
        headers=teacher_headers,
        json={
            "class_id": cls_id,
            "title": "Percentages Warmup",
            "difficulty": "easy",
            "question_codes": ["PCT-7-01", "PCT-7-02"],
        },
    )
    assert asg.status_code == 201

    gen = client.post(
        "/api/v1/teacher/questions/generate",
        headers=teacher_headers,
        json={"topic_kind": "equivalent_fraction", "grade_level": 6, "seed": 7},
    )
    assert gen.status_code == 200
    gen_body = gen.json()
    saved = client.post(
        "/api/v1/teacher/questions",
        headers=teacher_headers,
        json={
            "topic_slug": gen_body["topic_slug"],
            "grade_level": gen_body["grade_level"],
            "difficulty": gen_body["difficulty"],
            "stem": gen_body["stem"],
            "options": gen_body["options"],
            "check_expr": gen_body["check_expr"],
            "hint": gen_body["hint"],
            "solution_explanation": gen_body["solution_explanation"],
            "expected_reasoning": gen_body["expected_reasoning"],
        },
    )
    assert saved.status_code == 201
    assert saved.json()["status"] == "draft"

    # Teacher CSV report
    demo_class_id = client.get("/api/v1/teacher/classes", headers=teacher_headers).json()[-1]["id"]
    rep = client.get(
        f"/api/v1/reports/teacher/class/{demo_class_id}?format=csv", headers=teacher_headers
    )
    assert rep.status_code == 200
    assert "student_label" in rep.text

    # Two-distinct-authenticated-reviewer enforcement + rationale requirement on concept edges
    edge_id = client.get("/api/v1/catalog/concepts").json()["edges"][0]["id"]
    assert (
        client.post(
            f"/api/v1/catalog/concepts/edges/{edge_id}/review",
            headers=teacher_headers,
            json={"action": "approve", "rationale": "short"},
        ).status_code
        == 422
    )
    r1 = client.post(
        f"/api/v1/catalog/concepts/edges/{edge_id}/review",
        headers=teacher_headers,
        json={
            "action": "approve",
            "reviewer_name": "Reviewer One",
            "rationale": "Concept order verified against draft lesson plan.",
        },
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "draft"  # 1 reviewer cannot approve unilaterally!

    # Same authenticated user trying a spoofed second reviewer_name must STILL be rejected!
    r_spoof = client.post(
        f"/api/v1/catalog/concepts/edges/{edge_id}/review",
        headers=teacher_headers,
        json={
            "action": "approve",
            "reviewer_name": "Fake Second Reviewer",
            "rationale": "Attempting duplicate self-approval.",
        },
    )
    assert r_spoof.status_code == 422

    admin_headers = _login(client, "admin.demo@roottrace.local", "AdminDemo!2026")
    r2 = client.post(
        f"/api/v1/catalog/concepts/edges/{edge_id}/review",
        headers=admin_headers,
        json={
            "action": "approve",
            "reviewer_name": "Reviewer Two",
            "rationale": "Independent second check confirms prerequisite sequence.",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "approved"


def test_audit_security_and_validation_regressions(tmp_path: Path) -> None:
    import pytest

    # AUDIT-005: Empty/short AUTH_SECRET_KEY rejected in production
    with pytest.raises(ValueError, match="AUTH_SECRET_KEY"):
        create_app(
            Settings(
                app_env="production",
                database_url=f"sqlite:///{(tmp_path / 'prod.db').as_posix()}",
                auth_secret_key="",
                seed_demo_data=False,
            )
        )

    client = _make_platform_client(tmp_path)
    t_headers = _login(client, "teacher.demo@roottrace.local", "TeacherDemo!2026")
    s_headers = _login(client, "student.demo@roottrace.local", "StudentDemo!2026")
    s2_headers = _login(client, "arjun.demo@roottrace.local", "StudentDemo!2026")

    # AUDIT-011: Security & no-store headers present on API responses
    health_hdrs = client.get("/api/v1/health").headers
    assert health_hdrs.get("x-content-type-options") == "nosniff"
    assert health_hdrs.get("x-frame-options") == "DENY"
    assert health_hdrs.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert health_hdrs.get("cache-control") == "no-store"

    # AUDIT-003: CSV formula injection neutralized
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "csv@test.local",
            "password": "Password!1",
            "display_name": "=CMD|' /C calc'!A0",
            "role": "student",
            "join_code": "6A-DEMO",
        },
    )
    cls_id = client.get("/api/v1/teacher/classes", headers=t_headers).json()[0]["id"]
    csv_text = client.get(
        f"/api/v1/reports/teacher/class/{cls_id}?format=csv", headers=t_headers
    ).text
    assert "'=CMD|" in csv_text
    assert "\n=CMD|" not in csv_text

    # AUDIT-004: Malformed draft question option -> 422 (never 500)
    bad_q = client.post(
        "/api/v1/teacher/questions",
        headers=t_headers,
        json={
            "topic_slug": "c6-fractions",
            "grade_level": 6,
            "difficulty": "easy",
            "stem": "Valid test question stem here?",
            "options": [
                {"label": "Missing key", "is_correct": True},
                {"key": "B", "label": "Two", "is_correct": False},
            ],
            "check_expr": "text one",
            "hint": "Some hint",
            "solution_explanation": "Some explanation",
        },
    )
    assert bad_q.status_code == 422

    # AUDIT-004b: Invalid evidence_record_id -> 422 (never 500)
    bad_fb = client.post(
        "/api/v1/teacher/reviews",
        headers=t_headers,
        json={
            "diagnosis_result_id": 1,
            "evidence_record_id": 999999,
            "verdict": "useful",
            "comment": "invalid",
        },
    )
    assert bad_fb.status_code == 422

    # AUDIT-006: Cross-class assignment_id & cross-student diagnosis_result_id blocked (403)
    admin_headers = _login(client, "admin.demo@roottrace.local", "AdminDemo!2026")
    inv_code = client.post(
        "/api/v1/admin/teacher-invites",
        headers=admin_headers,
        json={"email_hint": "t2.audit@school.local"},
    ).json()["invite_code"]
    t2_tok = client.post(
        "/api/v1/auth/register",
        json={
            "email": "t2.audit@school.local",
            "password": "Password!1",
            "display_name": "Teacher Two",
            "role": "teacher",
            "invite_code": inv_code,
        },
    ).json()["token"]
    t2_headers = {"Authorization": f"Bearer {t2_tok}"}
    cls2 = client.post(
        "/api/v1/teacher/classes", headers=t2_headers, json={"name": "Private", "grade_level": 7}
    ).json()["id"]
    asg2 = client.post(
        "/api/v1/teacher/assignments",
        headers=t2_headers,
        json={"class_id": cls2, "title": "Private Quiz", "question_codes": ["D01"]},
    ).json()["id"]
    assert (
        client.post(
            "/api/v1/catalog/questions/D01/attempt",
            headers=s_headers,
            json={"selected_option_key": "B", "assignment_id": asg2},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/catalog/exercises/E01/attempt",
            headers=s2_headers,
            json={"option_key": "A", "attempt": 1, "diagnosis_result_id": 1},
        ).status_code
        == 403
    )

    # AUDIT-008: Generator produces distinct options across 200 seeds
    for kind in ["equivalent_fraction", "percent_of", "linear_equation", "cuboid_volume"]:
        for seed in range(1, 51):
            g = client.post(
                "/api/v1/teacher/questions/generate",
                headers=t_headers,
                json={"topic_kind": kind, "grade_level": 7, "difficulty": "medium", "seed": seed},
            ).json()
            labels = [o["label"] for o in g["options"]]
            assert len(labels) == len(set(labels)), (kind, seed, labels)

    # AUDIT-009 & 010: Empty MCQ rejected (422), duplicate exercise deduped everywhere, bad code 422
    assert (
        client.post(
            "/api/v1/catalog/questions/D01/attempt", headers=s_headers, json={"explanation": None}
        ).status_code
        == 422
    )
    for _ in range(3):
        client.post(
            "/api/v1/catalog/exercises/E01/attempt",
            headers=s_headers,
            json={"option_key": "A", "attempt": 1},
        )
    prog = client.get("/api/v1/student/progress", headers=s_headers).json()
    c5 = next(t for t in prog["topics"] if t["topic_slug"] == "c5-fractions")
    assert c5["exercises_completed"] == 1
    dash = client.get("/api/v1/student/dashboard", headers=s_headers).json()
    assert dash["summary"]["exercises_completed"] == 1
    hist = client.get("/api/v1/student/history", headers=s_headers).json()
    assert sum(1 for ea in hist["exercise_attempts"] if ea["exercise_code"] == "E01") >= 3
    roster = client.get(f"/api/v1/teacher/classes/{cls_id}/students", headers=t_headers).json()
    ananya = next(st for st in roster if st["email"] == "student.demo@roottrace.local")
    assert ananya["exercises_completed"] == 1
    assert (
        client.post(
            "/api/v1/teacher/assignments",
            headers=t_headers,
            json={"class_id": cls_id, "title": "Bad", "question_codes": ["DOES-NOT-EXIST"]},
        ).status_code
        == 422
    )

    # AUDIT-007: Per-account login limit returns 429 without blocking another account
    login_statuses = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "student.demo@roottrace.local", "password": "wrong"},
        ).status_code
        for _ in range(14)
    ]
    assert 429 in login_statuses
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "arjun.demo@roottrace.local", "password": "StudentDemo!2026"},
        ).status_code
        == 200
    )


def test_consent_gated_enrollment_and_admin_controls(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path)
    admin_headers = _login(client, "admin.demo@roottrace.local", "AdminDemo!2026")
    t_inv = client.post(
        "/api/v1/admin/teacher-invites",
        headers=admin_headers,
        json={"email_hint": "consent.t@school.local"},
    ).json()["invite_code"]
    t_tok = client.post(
        "/api/v1/auth/register",
        json={
            "email": "consent.t@school.local",
            "password": "Password!1",
            "display_name": "Consent Teacher",
            "role": "teacher",
            "invite_code": t_inv,
        },
    ).json()["token"]
    t_headers = {"Authorization": f"Bearer {t_tok}"}
    s_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "private.s@school.local",
            "password": "Password!1",
            "display_name": "Private Student",
            "role": "student",
        },
    ).json()
    s_headers = {"Authorization": f"Bearer {s_reg['token']}"}
    s_id = s_reg["user"]["id"]

    cls_id = client.post(
        "/api/v1/teacher/classes", headers=t_headers, json={"name": "Consent 6B", "grade_level": 6}
    ).json()["id"]

    # Teacher inviting student by email must NOT grant immediate access!
    invite = client.post(
        f"/api/v1/teacher/classes/{cls_id}/students",
        headers=t_headers,
        json={"email": "private.s@school.local"},
    )
    assert invite.status_code == 201
    assert invite.json()["status"] == "pending"
    assert client.get(f"/api/v1/teacher/students/{s_id}", headers=t_headers).status_code == 403

    invs = client.get("/api/v1/student/invitations", headers=s_headers).json()
    assert len(invs) == 1
    assert (
        client.post(
            f"/api/v1/student/invitations/{invs[0]['membership_id']}/respond",
            headers=s_headers,
            json={"action": "accept"},
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/teacher/students/{s_id}", headers=t_headers).status_code == 200

    # Admin cannot deactivate self; deactivating student blocks subsequent /me
    me_admin = client.get("/api/v1/auth/me", headers=admin_headers).json()
    assert (
        client.patch(
            f"/api/v1/admin/users/{me_admin['id']}",
            headers=admin_headers,
            json={"is_active": False},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/v1/admin/users/{s_id}", headers=admin_headers, json={"is_active": False}
        ).status_code
        == 200
    )
    assert client.get("/api/v1/auth/me", headers=s_headers).status_code == 401


def test_csrf_protection_and_shared_db_rate_limiter(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path)

    # Cross-origin login (including sandboxed "null" origin) rejected
    for bad_origin in ("https://evil.example", "null"):
        bad_orig = client.post(
            "/api/v1/auth/login",
            headers={"Origin": bad_origin},
            json={"email": "student.demo@roottrace.local", "password": "StudentDemo!2026"},
        )
        assert bad_orig.status_code == 403
        assert bad_orig.json()["error"]["code"] == "csrf_origin_rejected"

    # Cookie login sets rt_session (HttpOnly) + rt_csrf (readable)
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "student.demo@roottrace.local", "password": "StudentDemo!2026"},
    )
    assert ok_login.status_code == 200
    csrf_tok = client.cookies.get("rt_csrf")
    assert csrf_tok

    # Cookie-authenticated POST without X-CSRF-Token is blocked
    no_csrf = client.post(
        "/api/v1/student/goals",
        json={"period": "daily", "target_count": 2, "label": "No CSRF test"},
    )
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "csrf_token_invalid"

    # Mismatched X-CSRF-Token is blocked
    bad_csrf = client.post(
        "/api/v1/student/goals",
        headers={"X-CSRF-Token": "wrong-token"},
        json={"period": "daily", "target_count": 2, "label": "Bad CSRF test"},
    )
    assert bad_csrf.status_code == 403

    # Matching X-CSRF-Token succeeds
    good_csrf = client.post(
        "/api/v1/student/goals",
        headers={"X-CSRF-Token": csrf_tok},
        json={"period": "daily", "target_count": 2, "label": "Valid CSRF goal"},
    )
    assert good_csrf.status_code == 201

    # Shared DB-backed rate limiter across TWO separate app instances
    db_url = f"sqlite:///{(tmp_path / 'shared_rl.db').as_posix()}"
    dist_dir = tmp_path / "dist"
    app1 = create_app(
        Settings(
            frontend_dist_dir=dist_dir,
            database_url=db_url,
            auth_secret_key="shared-rl-secret-key-for-testing-only",
            seed_demo_data=False,
        )
    )
    app2 = create_app(
        Settings(
            frontend_dist_dir=dist_dir,
            database_url=db_url,
            auth_secret_key="shared-rl-secret-key-for-testing-only",
            seed_demo_data=False,
        )
    )
    for _ in range(15):
        assert app1.state.diagnosis_limiter.allow("shared:key") is True
    for _ in range(15):
        assert app2.state.diagnosis_limiter.allow("shared:key") is True
    assert app1.state.diagnosis_limiter.allow("shared:key") is False


def test_audit_012_false_positives_negation_and_safety_normalization(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path, safety_terms=["fixture_unsafe_word"])
    s_headers = _login(client, "student.demo@roottrace.local", "StudentDemo!2026")

    # PCT-7-01: Correct meaning of 25% out of 100 must NOT trigger PCT-M01
    r_pct_ok = client.post(
        "/api/v1/catalog/questions/PCT-7-01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "25% means 25 out of 100, so 25% of 80 is 20.",
        },
    ).json()
    assert r_pct_ok["outcome"] == "correct"
    assert r_pct_ok["findings"] == []

    # True positive still caught
    r_pct_bad = client.post(
        "/api/v1/catalog/questions/PCT-7-01/attempt",
        headers=s_headers,
        json={"selected_option_key": "B", "explanation": "25% means 25 apples."},
    ).json()
    assert [f["misconception_code"] for f in r_pct_bad["findings"]] == ["PCT-M01"]

    # GEO-5-02: Contrast clause accurately defining area must NOT trigger GEO-M01
    r_geo_ok = client.post(
        "/api/v1/catalog/questions/GEO-5-02/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "Area is length x width, but perimeter is 2 x (5 + 3) = 16.",
        },
    ).json()
    assert r_geo_ok["outcome"] == "correct"
    assert r_geo_ok["findings"] == []

    # True positive for perimeter still caught
    r_geo_bad = client.post(
        "/api/v1/catalog/questions/GEO-5-02/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "B",
            "explanation": "For perimeter I multiplied length x width.",
        },
    ).json()
    assert [f["misconception_code"] for f in r_geo_bad["findings"]] == ["GEO-M01"]

    # D01 cross-clause meta-negation
    for negated_text in [
        "That idea is wrong, because 8 is greater than 4.",
        "I thought 8 is greater than 4, but that is wrong.",
        "No, that is false: 8 is greater than 4.",
    ]:
        r_neg = client.post(
            "/api/v1/catalog/questions/D01/attempt",
            headers=s_headers,
            json={"selected_option_key": "B", "explanation": negated_text},
        ).json()
        assert r_neg["findings"] == [], negated_text
        assert r_neg["not_confirmed"] == [{"misconception_id": "M01", "reason": "negated"}]

    # Positive control and separate sentence stay detected
    r_pos = client.post(
        "/api/v1/catalog/questions/D01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "1/8 is greater because 8 is greater than 4.",
        },
    ).json()
    assert [f["misconception_code"] for f in r_pos["findings"]] == ["M01"]
    r_sep = client.post(
        "/api/v1/catalog/questions/D01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "My first guess was wrong. 8 is greater than 4.",
        },
    ).json()
    assert [f["misconception_code"] for f in r_sep["findings"]] == ["M01"]

    # Legacy /api/v1/diagnoses respects cross-clause meta-negation too
    r_leg = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": "D01",
            "option_id": "B",
            "explanation": "That idea is wrong, because 8 is greater than 4.",
        },
    ).json()
    assert r_leg["findings"] == []

    # DAT-M01 guard: counting stars and multiplying by key is valid reasoning
    r_dat_ok = client.post(
        "/api/v1/catalog/questions/DAT-5-02/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "I counted 3 stars and multiplied by 2 to get 6.",
        },
    ).json()
    assert r_dat_ok["findings"] == []

    # Safety normalization catches zero-width obfuscation
    r_zw = client.post(
        "/api/v1/catalog/questions/D01/attempt",
        headers=s_headers,
        json={"selected_option_key": "A", "explanation": "fixture\u200b_unsafe_word"},
    ).json()
    assert r_zw["outcome"] == "safety_stop"
    assert r_zw["is_correct"] is None


def test_int_6_01_reasoning_latest_attempt_and_admin_rbac(tmp_path: Path) -> None:
    client = _make_platform_client(tmp_path, safety_terms=["fixture_unsafe_word"])
    s_headers = _login(client, "student.demo@roottrace.local", "StudentDemo!2026")
    t_headers = _login(client, "teacher.demo@roottrace.local", "TeacherDemo!2026")
    admin_headers = _login(client, "admin.demo@roottrace.local", "AdminDemo!2026")

    # Case A: Correct answer + explicitly ignoring negative sign -> INT-M01 conflict
    ra = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": (
                "I ignored the negative sign and treated -3 as positive 3. Then I added 3 and 5."
            ),
        },
    )
    assert ra.status_code == 200
    da = ra.json()
    assert da["is_correct"] is True
    assert da["outcome"] == "correct_with_conflicting_reasoning"
    assert "explanation_conflicts_with_answer" in da["notices"]
    assert [f["misconception_code"] for f in da["findings"]] == ["INT-M01"]
    assert da["findings"][0]["quote"] == "ignored the negative sign"
    assert da["explanation"]["text"] != da["solution_explanation"]

    # Case B: Incorrect answer (-8) + added 3 and 5 and kept negative sign -> INT-M02
    rb = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "B",
            "explanation": "I added 3 and 5 to get 8, then kept the negative sign from -3.",
        },
    )
    assert rb.status_code == 200
    db_json = rb.json()
    assert db_json["is_correct"] is False
    assert db_json["outcome"] == "evidence_supported_finding"
    assert [f["misconception_code"] for f in db_json["findings"]] == ["INT-M02"]
    assert db_json["findings"][0]["strength"] == "choice_and_explanation"

    # Case C: Correct answer + questionable arithmetic (no INT-M02 false positive!)
    rc = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": "I got 2 because I added 3 and 5, then subtracted 6.",
        },
    )
    assert rc.status_code == 200
    dc = rc.json()
    assert dc["is_correct"] is True
    assert dc["outcome"] == "correct"
    assert dc["findings"] == []
    assert "reasoning_not_validated" in dc["notices"]
    assert dc["explanation"]["text"] == "I got 2 because I added 3 and 5, then subtracted 6."
    assert dc["solution_explanation"] == "-3 + 5 = 2 on the integer number line."

    # Reload latest-attempt returns Case C (not Case A or B)
    latest = client.get("/api/v1/catalog/questions/INT-6-01/latest-attempt", headers=s_headers)
    assert latest.status_code == 200
    lat = latest.json()
    assert lat["explanation"]["text"] == "I got 2 because I added 3 and 5, then subtracted 6."
    assert lat["solution_explanation"] == "-3 + 5 = 2 on the integer number line."
    assert lat["diagnosis_result_id"] == dc["diagnosis_result_id"]

    # Case D: Correct answer + valid number line reasoning -> clean correct, no notice
    rd = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={
            "selected_option_key": "A",
            "explanation": (
                "I start at -3 and move 5 steps to the right on the number line, so I reach 2."
            ),
        },
    ).json()
    assert rd["outcome"] == "correct"
    assert rd["findings"] == []
    assert "reasoning_not_validated" not in rd["notices"]

    # Whitespace-only explanation treated as not_provided
    rw = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={"selected_option_key": "A", "explanation": "   "},
    ).json()
    assert rw["explanation"]["status"] == "not_provided"
    assert rw["explanation"]["text"] is None

    # Repeat identical explanation twice -> Teacher Review returns distinct attempt_ids
    r_rep1 = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={"selected_option_key": "A", "explanation": "Repeated test explanation text."},
    ).json()
    r_rep2 = client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={"selected_option_key": "A", "explanation": "Repeated test explanation text."},
    ).json()
    assert r_rep1["diagnosis_result_id"] != r_rep2["diagnosis_result_id"]
    reviews = client.get("/api/v1/teacher/reviews", headers=t_headers).json()
    matched = [r for r in reviews if r["redacted_explanation"] == "Repeated test explanation text."]
    assert len(matched) == 2
    assert matched[0]["attempt_id"] != matched[1]["attempt_id"]
    assert matched[0]["created_at"]

    # Safety stop never leaks via latest-attempt
    client.post(
        "/api/v1/catalog/questions/INT-6-01/attempt",
        headers=s_headers,
        json={"selected_option_key": "A", "explanation": "Contains fixture_unsafe_word"},
    )
    lat_safe = client.get(
        "/api/v1/catalog/questions/INT-6-01/latest-attempt", headers=s_headers
    ).json()
    assert lat_safe["outcome"] == "safety_stop"
    assert lat_safe["explanation"]["text"] is None
    assert "fixture_unsafe_word" not in str(lat_safe)

    # Clear cookies set by _login so unauthenticated requests are genuinely anonymous
    client.cookies.clear()

    # Admin RBAC enforcement across every /api/v1/admin/* endpoint
    admin_paths = [
        ("GET", "/api/v1/admin/overview"),
        ("GET", "/api/v1/admin/users"),
        ("GET", "/api/v1/admin/teacher-invites"),
        ("GET", "/api/v1/admin/catalog-summary"),
    ]
    for method, path in admin_paths:
        assert client.request(method, path).status_code == 401
        assert client.request(method, path, headers=s_headers).status_code == 403
        assert client.request(method, path, headers=t_headers).status_code == 403
        assert client.request(method, path, headers=admin_headers).status_code == 200
    assert (
        client.patch(
            "/api/v1/admin/users/1", headers=t_headers, json={"is_active": False}
        ).status_code
        == 403
    )
    # Teacher/anon cannot access student's latest-attempt endpoint
    assert client.get("/api/v1/catalog/questions/INT-6-01/latest-attempt").status_code == 401
    assert (
        client.get(
            "/api/v1/catalog/questions/INT-6-01/latest-attempt", headers=t_headers
        ).status_code
        == 403
    )
