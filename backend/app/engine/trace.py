from __future__ import annotations

from collections import deque

from backend.app.content.loader import ContentBundle
from backend.app.schemas.diagnosis import ConceptRefOut, TraceOut

NO_REVIEWED_PATH_MSG = "No reviewed prerequisite path is available yet."
NOT_NEEDED_MSG = "This idea is itself the starting point; no prerequisite trace is needed."


def compute_trace(bundle: ContentBundle, suspected_gap: str, observed_concept: str) -> TraceOut:
    """Compute approved-only BFS prerequisite trace from suspected_gap to observed_concept."""
    if suspected_gap == observed_concept:
        return TraceOut(status="not_needed", message=NOT_NEEDED_MSG, steps=[])

    # Build adjacency list from approved edges only, sorted by target concept ID
    adj: dict[str, list[str]] = {}
    for edge in bundle.edges:
        if edge.status != "approved":
            continue
        adj.setdefault(edge.from_concept, []).append(edge.to_concept)
    for targets in adj.values():
        targets.sort()

    queue: deque[list[str]] = deque([[suspected_gap]])
    visited: set[str] = {suspected_gap}

    while queue:
        path = queue.popleft()
        current = path[-1]
        for nxt in adj.get(current, []):
            if nxt in visited:
                continue
            new_path = [*path, nxt]
            if nxt == observed_concept:
                steps = [
                    ConceptRefOut(concept_id=cid, name=bundle.concepts[cid].name)
                    for cid in new_path
                ]
                return TraceOut(
                    status="reviewed_path",
                    message="Reviewed prerequisite path found.",
                    steps=steps,
                )
            visited.add(nxt)
            queue.append(new_path)

    return TraceOut(status="no_reviewed_path", message=NO_REVIEWED_PATH_MSG, steps=[])
