from __future__ import annotations

import json
import shutil
from pathlib import Path

from backend.app.content.loader import load_content
from backend.app.engine.trace import compute_trace

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _setup_approved_graph(tmp_path: Path, reverse_edges: bool = False) -> Path:
    content_dir = tmp_path / "content"
    reviews_dir = tmp_path / "reviews"
    shutil.copytree(_REPO_ROOT / "content", content_dir)
    shutil.copytree(_REPO_ROOT / "docs" / "REVIEWS", reviews_dir)

    concepts = json.loads((content_dir / "concepts.json").read_text(encoding="utf-8"))
    # Approve F1->F2, F2->F3, F3->F5; leave F2->F4 as draft and F4->F5 as rejected
    for edge in concepts["edges"]:
        if (edge["from"], edge["to"]) in {("F1", "F2"), ("F2", "F3"), ("F3", "F5")}:
            edge["status"] = "approved"
            edge["reviewers"] = [
                {"name": "Reviewer A", "role": "teacher"},
                {"name": "Reviewer B", "role": "educator"},
            ]
            edge["reviewed_on"] = "2026-12-19"
            edge["rationale"] = "Approved path"
        elif (edge["from"], edge["to"]) == ("F4", "F5"):
            edge["status"] = "rejected"

    if reverse_edges:
        concepts["edges"].reverse()

    (content_dir / "concepts.json").write_text(json.dumps(concepts), encoding="utf-8")
    (reviews_dir / "graph-review-log.md").write_text(
        "| From | To | Status | Reviewers | Reviewed On | Rationale |\n"
        "|---|---|---|---|---|---|\n"
        "| F1 | F2 | approved | Reviewer A, Reviewer B | 2026-12-19 | Approved path |\n"
        "| F2 | F3 | approved | Reviewer A, Reviewer B | 2026-12-19 | Approved path |\n"
        "| F3 | F5 | approved | Reviewer A, Reviewer B | 2026-12-19 | Approved path |\n",
        encoding="utf-8",
    )
    return tmp_path


def test_trace_ignores_draft_and_rejected_edges() -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    trace = compute_trace(bundle, "F2", "F5")
    assert trace.status == "no_reviewed_path"
    assert trace.message == "No reviewed prerequisite path is available yet."
    assert trace.steps == []


def test_trace_not_needed_when_gap_equals_observed() -> None:
    bundle = load_content(_REPO_ROOT / "content", _REPO_ROOT / "docs" / "REVIEWS")
    trace = compute_trace(bundle, "F1", "F1")
    assert trace.status == "not_needed"
    assert (
        trace.message == "This idea is itself the starting point; no prerequisite trace is needed."
    )


def test_trace_finds_approved_path_independent_of_edge_order(tmp_path: Path) -> None:
    base1 = _setup_approved_graph(tmp_path / "fwd", reverse_edges=False)
    base2 = _setup_approved_graph(tmp_path / "rev", reverse_edges=True)

    b1 = load_content(base1 / "content", base1 / "reviews")
    b2 = load_content(base2 / "content", base2 / "reviews")

    t1 = compute_trace(b1, "F1", "F5")
    t2 = compute_trace(b2, "F1", "F5")

    assert t1 == t2
    assert t1.status == "reviewed_path"
    assert [s.concept_id for s in t1.steps] == ["F1", "F2", "F3", "F5"]
    # F4->F6 is draft, so F4->F6 must not be reachable
    assert compute_trace(b1, "F4", "F6").status == "no_reviewed_path"
