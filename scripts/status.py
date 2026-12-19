"""Print RootTrace measurement and content status."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from backend.app.content.loader import load_content


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    bundle = load_content(root / "content", root / "docs" / "REVIEWS")
    approved = sum(1 for e in bundle.edges if e.status == "approved")
    draft = sum(1 for e in bundle.edges if e.status == "draft")
    print("accuracy: not measured")
    print(f"content_version: {bundle.content_version}")
    print(f"items: {len(bundle.items)}, misconceptions: {len(bundle.misconceptions)}, exercises: {len(bundle.exercises)}")
    print(f"edges: approved={approved}, draft={draft}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
