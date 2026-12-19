from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from backend.app.content.models import Concept, PrerequisiteEdge


@dataclass(frozen=True)
class GraphReviewEntry:
    from_concept: str
    to_concept: str
    status: str
    reviewer_names: frozenset[str]
    reviewed_on: str


def parse_graph_review_log(log_path: Path) -> dict[tuple[str, str], GraphReviewEntry]:
    """Parse markdown table entries from docs/REVIEWS/graph-review-log.md."""
    if not log_path.is_file():
        return {}
    entries: dict[tuple[str, str], GraphReviewEntry] = {}
    for raw_line in log_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or line.startswith("| From") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 5:
            continue
        from_c, to_c, status, reviewers_str, reviewed_on = cells[:5]
        if not from_c or not to_c:
            continue
        reviewer_names = frozenset(
            name.strip() for name in reviewers_str.split(",") if name.strip()
        )
        entries[(from_c, to_c)] = GraphReviewEntry(
            from_concept=from_c,
            to_concept=to_c,
            status=status,
            reviewer_names=reviewer_names,
            reviewed_on=reviewed_on,
        )
    return entries


def validate_graph(
    concepts: list[Concept],
    edges: list[PrerequisiteEdge],
    review_log_path: Path | None = None,
) -> None:
    """Validate prerequisite graph endpoints, acyclicity, and approval governance."""
    concept_ids = {c.id for c in concepts}
    adj: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        if edge.from_concept not in concept_ids:
            raise ValueError(f"Edge source concept does not exist: {edge.from_concept!r}")
        if edge.to_concept not in concept_ids:
            raise ValueError(f"Edge target concept does not exist: {edge.to_concept!r}")
        if edge.from_concept == edge.to_concept:
            raise ValueError(f"Self-loop edge is not allowed: {edge.from_concept!r}")
        adj[edge.from_concept].append(edge.to_concept)

    # Cycle detection via 3-color DFS
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited

    def dfs(node: str) -> None:
        state[node] = 1
        for nxt in adj.get(node, []):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                raise ValueError(f"Cycle detected in prerequisite graph involving {nxt!r}")
            if nxt_state == 0:
                dfs(nxt)
        state[node] = 2

    for cid in concept_ids:
        if state.get(cid, 0) == 0:
            dfs(cid)

    log_entries = parse_graph_review_log(review_log_path) if review_log_path else {}

    for edge in edges:
        if edge.status == "approved":
            distinct_names = {r.name.strip() for r in edge.reviewers if r.name.strip()}
            if len(distinct_names) < 2:
                raise ValueError(
                    f"Approved edge {edge.from_concept}->{edge.to_concept} requires at least "
                    f"two distinct reviewers, got {len(distinct_names)}"
                )
            if edge.reviewed_on is None:
                raise ValueError(
                    f"Approved edge {edge.from_concept}->{edge.to_concept} "
                    "requires reviewed_on date"
                )
            if review_log_path is not None:
                entry = log_entries.get((edge.from_concept, edge.to_concept))
                if entry is None or entry.status != "approved":
                    raise ValueError(
                        f"Approved edge {edge.from_concept}->{edge.to_concept} is missing from "
                        f"{review_log_path.name}"
                    )
                if entry.reviewer_names != frozenset(distinct_names):
                    raise ValueError(
                        f"Approved edge {edge.from_concept}->{edge.to_concept} reviewers do not "
                        f"match {review_log_path.name}"
                    )
                if entry.reviewed_on != edge.reviewed_on.isoformat():
                    raise ValueError(
                        f"Approved edge {edge.from_concept}->{edge.to_concept} "
                        f"reviewed_on does not match {review_log_path.name}"
                    )
