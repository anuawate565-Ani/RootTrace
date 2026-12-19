"""Scan product code and public docs for forbidden claims (Section 14)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

FORBIDDEN_PHRASES = (
    "learning gain",
    "improves learning",
    "students learn faster",
    "mastery",
    "proven",
    "research shows this improves outcomes",
    "fix the foundation",
    "knows what you understand",
    "reads your mind",
    "measures understanding",
)

ACCURACY_PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?%\s*(?:accuracy|accurate)\b", re.IGNORECASE)

SCAN_TARGETS = (
    "frontend/src",
    "backend/app",
    "README.md",
    "docs/PITCH.md",
    "docs/DEMO.md",
)


def scan_repo(root: Path) -> list[str]:
    violations: list[str] = []
    for rel in SCAN_TARGETS:
        target = root / rel
        if not target.exists():
            continue
        files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
        for path in files:
            text = path.read_text(encoding="utf-8", errors="ignore")
            lowered = text.lower()
            for phrase in FORBIDDEN_PHRASES:
                if phrase in lowered:
                    violations.append(f"{path.relative_to(root)}: forbidden phrase '{phrase}'")
            if ACCURACY_PERCENT_RE.search(text):
                violations.append(f"{path.relative_to(root)}: forbidden accuracy percentage")
    return violations


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    violations = scan_repo(root)
    if violations:
        for v in violations:
            print(f"CLAIM VIOLATION: {v}", file=sys.stderr)
        return 1
    print("Claims check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
