from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True, scope="function")
def _isolated_test_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every test function its own isolated SQLite database and rate-limit buckets."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
