from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app

_REPO_ROOT = Path(__file__).resolve().parents[3]

ITEM_MATRIX = [
    (
        "D01",
        "B",
        "A",
        "M01",
        "E01",
        "1/8 is greater because 8 is greater than 4.",
        "8 is greater than 4",
        "A bigger bottom number does not make a fraction bigger.",
        "no_reviewed_path",
    ),
    (
        "D02",
        "B",
        "A",
        "M02",
        "E02",
        "3/8 has a bigger top number because 3 is greater than 2.",
        "bigger top number",
        "A bigger top number does not make a fraction bigger.",
        "no_reviewed_path",
    ),
    (
        "D03",
        "A",
        "B",
        "M03",
        "E03",
        "3/5 means two separate numbers, 3 and 5.",
        "two separate numbers",
        "A fraction is not two separate numbers.",
        "no_reviewed_path",
    ),
    (
        "D04",
        "B",
        "A",
        "M04",
        "E04",
        "To add 1/2 + 1/3, I add the tops and add the bottoms.",
        "add the tops",
        "You should not add the tops when bottom numbers differ.",
        "no_reviewed_path",
    ),
    (
        "D05",
        "A",
        "B",
        "M05",
        "E05",
        "Bar B shows 1/3 because pieces can have different sizes.",
        "different sizes",
        "Parts do not have different sizes to show 1/3.",
        "not_needed",
    ),
    (
        "D06",
        "B",
        "A",
        "M06",
        "E06",
        "Adding 1 to both the top and the bottom keeps the fraction equal.",
        "Adding 1 to both",
        "Adding the same number to the top and the bottom does not keep fractions equal.",
        "no_reviewed_path",
    ),
]


def _make_client(tmp_path: Path) -> TestClient:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text("<!doctype html><html></html>", encoding="utf-8")

    content_dir = tmp_path / "content"
    reviews_dir = tmp_path / "reviews"
    shutil.copytree(_REPO_ROOT / "content", content_dir)
    shutil.copytree(_REPO_ROOT / "docs" / "REVIEWS", reviews_dir)

    settings = Settings(
        frontend_dist_dir=dist_dir,
        content_dir=content_dir,
        reviews_dir=reviews_dir,
    )
    return TestClient(create_app(settings))


@pytest.mark.parametrize(
    (
        "item_id",
        "correct_opt",
        "misconception_opt",
        "misconception_id",
        "exercise_id",
        "demo_expl",
        "expected_quote",
        "negated_expl",
        "expected_trace",
    ),
    ITEM_MATRIX,
)
def test_all_six_items_full_matrix(
    tmp_path: Path,
    item_id: str,
    correct_opt: str,
    misconception_opt: str,
    misconception_id: str,
    exercise_id: str,
    demo_expl: str,
    expected_quote: str,
    negated_expl: str,
    expected_trace: str,
) -> None:
    client = _make_client(tmp_path)

    # 1. Reasoning options Mode A: correct + R1 (correct) -> no findings, no pattern checks
    r_corr = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": correct_opt,
            "explanation": None,
            "reasoning_option_id": f"{item_id}_R1",
        },
    )
    assert r_corr.status_code == 200
    assert r_corr.json()["correctness"] == {"is_correct": True, "correct_option_id": correct_opt}
    assert r_corr.json()["findings"] == []
    assert r_corr.json()["pattern_checks"] == []

    # 2. Reasoning options Mode A: correct + R2 (misconception) -> pattern_check only
    r_rmisc = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": correct_opt,
            "explanation": None,
            "reasoning_option_id": f"{item_id}_R2",
        },
    )
    assert r_rmisc.status_code == 200
    assert r_rmisc.json()["findings"] == []
    assert [p["misconception_id"] for p in r_rmisc.json()["pattern_checks"]] == [misconception_id]

    # 3. Reasoning options Mode A: incorrect + R4 (unsure) -> no findings
    r_unsure = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": misconception_opt,
            "explanation": None,
            "reasoning_option_id": f"{item_id}_R4",
        },
    )
    assert r_unsure.status_code == 200
    assert r_unsure.json()["findings"] == []

    # 4. Synthetic demo typed explanation -> grounded finding, exact quote, trace, exercise
    r_demo = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": misconception_opt,
            "explanation": demo_expl,
        },
    )
    assert r_demo.status_code == 200
    demo_body = r_demo.json()
    assert demo_body["correctness"]["is_correct"] is False
    assert len(demo_body["findings"]) == 1
    finding = demo_body["findings"][0]
    assert finding["misconception_id"] == misconception_id
    assert finding["strength"] == "choice_and_explanation"
    assert finding["quote"] == expected_quote
    text = demo_body["explanation"]["text"]
    assert text[finding["span"]["start"] : finding["span"]["end"]] == finding["quote"]
    assert finding["trace"]["status"] == expected_trace
    assert finding["exercise_id"] == exercise_id

    # 5. Contradictory explanation (correct option + misconception explanation)
    r_conflict = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": correct_opt,
            "explanation": demo_expl,
        },
    )
    assert r_conflict.status_code == 200
    conflict_body = r_conflict.json()
    assert conflict_body["correctness"]["is_correct"] is True
    assert conflict_body["findings"][0]["strength"] == "explanation_only"
    assert "explanation_conflicts_with_answer" in conflict_body["notices"]

    # 6. Negated explanation -> no findings, negated in not_confirmed
    r_neg = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": correct_opt,
            "explanation": negated_expl,
        },
    )
    assert r_neg.status_code == 200
    assert r_neg.json()["findings"] == []
    assert r_neg.json()["not_confirmed"] == [
        {"misconception_id": misconception_id, "reason": "negated"}
    ]

    # 7. PII redaction + cue preservation
    r_pii = client.post(
        "/api/v1/diagnoses",
        json={
            "item_id": item_id,
            "option_id": misconception_opt,
            "explanation": f"Email student@school.in or 9876543210; {demo_expl}",
        },
    )
    assert r_pii.status_code == 200
    pii_body = r_pii.json()
    assert pii_body["explanation"]["redactions"] == ["email", "mobile"]
    assert "personal_details_removed" in pii_body["notices"]
    assert pii_body["findings"][0]["quote"] == expected_quote

    # 8. Exercise GET and attempt flow
    ex_get = client.get(f"/api/v1/exercises/{exercise_id}")
    assert ex_get.status_code == 200
    ex_data = ex_get.json()
    assert "hint" not in ex_data
    assert "explanation" not in ex_data
    wrong_ex_opt = next(o["id"] for o in ex_data["options"] if o["id"] != "A")
    att1 = client.post(
        f"/api/v1/exercises/{exercise_id}/attempts",
        json={"option_id": wrong_ex_opt, "attempt": 1},
    ).json()
    assert att1["correct"] is False and att1["hint"]
    att2 = client.post(
        f"/api/v1/exercises/{exercise_id}/attempts",
        json={"option_id": wrong_ex_opt, "attempt": 2},
    ).json()
    assert att2["correct"] is False and att2["explanation"] and att2["correct_option_id"] == "A"
    att_ok = client.post(
        f"/api/v1/exercises/{exercise_id}/attempts",
        json={"option_id": "A", "attempt": 1},
    ).json()
    assert att_ok["correct"] is True and att_ok["explanation"]
