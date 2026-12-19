from __future__ import annotations

from pathlib import Path

from scripts.check_claims import scan_repo


def test_claims_check_passes_on_repo() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    assert scan_repo(repo_root) == []


def test_claims_check_fails_on_planted_phrase(tmp_path: Path) -> None:
    src = tmp_path / "frontend" / "src"
    src.mkdir(parents=True)
    (src / "bad.ts").write_text('export const msg = "This guarantees mastery!";', encoding="utf-8")
    violations = scan_repo(tmp_path)
    assert len(violations) == 1
    assert "mastery" in violations[0]
