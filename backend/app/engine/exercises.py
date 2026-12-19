from __future__ import annotations

from backend.app.content.loader import ContentBundle
from backend.app.errors import ApiError
from backend.app.schemas.common import VisualOut
from backend.app.schemas.exercises import (
    ExerciseAttemptIn,
    ExerciseAttemptOut,
    ExerciseOptionOut,
    ExerciseOut,
)


def get_exercise_view(bundle: ContentBundle, exercise_id: str) -> ExerciseOut:
    """Return exercise prompt and options without answers, hints, or explanations."""
    ex = bundle.exercises.get(exercise_id)
    if ex is None:
        raise ApiError(404, "not_found", f"Exercise not found: {exercise_id}")
    return ExerciseOut(
        id=ex.id,
        title=ex.title,
        prompt=ex.prompt,
        visual=VisualOut.model_validate(ex.visual.model_dump()) if ex.visual else None,
        options=[
            ExerciseOptionOut(
                id=opt.id,
                label=opt.label,
                visual=VisualOut.model_validate(opt.visual.model_dump()) if opt.visual else None,
            )
            for opt in ex.options
        ],
        content_version=bundle.content_version,
        status=ex.status,
    )


def evaluate_exercise_attempt(
    bundle: ContentBundle, exercise_id: str, body: ExerciseAttemptIn
) -> ExerciseAttemptOut:
    """Evaluate a stateless exercise attempt (1 or 2)."""
    ex = bundle.exercises.get(exercise_id)
    if ex is None:
        raise ApiError(404, "not_found", f"Exercise not found: {exercise_id}")

    if not any(opt.id == body.option_id for opt in ex.options):
        raise ApiError(
            422,
            "validation_failed",
            f"Unknown option_id {body.option_id!r} for exercise {exercise_id!r}",
        )

    correct_id = bundle.exercise_correct_option[ex.id]
    is_correct = body.option_id == correct_id
    if is_correct:
        return ExerciseAttemptOut(correct=True, explanation=ex.explanation)
    if body.attempt == 1:
        return ExerciseAttemptOut(correct=False, hint=ex.hint)
    return ExerciseAttemptOut(
        correct=False,
        explanation=ex.explanation,
        correct_option_id=correct_id,
    )
