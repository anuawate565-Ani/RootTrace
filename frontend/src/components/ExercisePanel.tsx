import { useEffect, useState } from "react";
import { fetchExercise, mapErrorMessage, submitExerciseAttempt } from "../lib/api";
import { DRAFT_BADGE_TEXT } from "../lib/copy";
import type { ExerciseAttemptResult, ExerciseView } from "../lib/types";
import { ErrorBanner } from "./ErrorBanner";
import { LoadingState } from "./FeedbackStates";
import { FractionText } from "./FractionText";
import { FractionVisual } from "./FractionVisual";
import { LightbulbIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";

interface ExercisePanelProps {
  exerciseId: string;
  onExerciseAttempt?: () => void;
}

export function ExercisePanel({ exerciseId, onExerciseAttempt }: ExercisePanelProps) {
  const [exercise, setExercise] = useState<ExerciseView | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [attemptCount, setAttemptCount] = useState(0);
  const [result, setResult] = useState<ExerciseAttemptResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setExercise(null);
    setSelectedId("");
    setAttemptCount(0);
    setResult(null);
    setError(null);

    fetchExercise(exerciseId)
      .then((data) => {
        if (active) setExercise(data);
      })
      .catch((err: unknown) => {
        if (active) setError(mapErrorMessage(err));
      });

    return () => {
      active = false;
    };
  }, [exerciseId]);

  const finished = result?.correct === true || attemptCount >= 2;

  async function handleCheck(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || finished || loading) return;
    const nextAttempt = (attemptCount + 1) as 1 | 2;
    setLoading(true);
    setError(null);
    try {
      const res = await submitExerciseAttempt(exerciseId, {
        option_id: selectedId,
        attempt: nextAttempt,
      });
      setAttemptCount(nextAttempt);
      setResult(res);
      onExerciseAttempt?.();
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  if (error && !exercise) return <ErrorBanner message={error} />;
  if (!exercise) return <LoadingState message="Loading practice exercise..." />;

  return (
    <div className="rounded-xl border border-violet-500/35 bg-slate-950/85 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-base font-bold text-white flex items-center gap-2">
          <LightbulbIcon className="h-5 w-5 text-amber-300 shrink-0" />
          <span>Practice: {exercise.title}</span>
        </h4>
        {exercise.status === "draft" ? (
          <StatusBadge tone="amber">{DRAFT_BADGE_TEXT}</StatusBadge>
        ) : null}
      </div>

      <p className="text-slate-100">
        <FractionText text={exercise.prompt} />
      </p>
      {exercise.visual ? <FractionVisual visual={exercise.visual} /> : null}

      <form onSubmit={handleCheck} className="space-y-3">
        <fieldset className="space-y-2" disabled={finished || loading}>
          <legend className="sr-only">{exercise.title} options</legend>
          {exercise.options.map((opt) => {
            const checked = selectedId === opt.id;
            return (
              <label
                key={opt.id}
                className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 transition-colors ${
                  checked
                    ? "border-violet-400 bg-violet-950/50 text-white"
                    : "border-slate-700 bg-slate-900/80 text-slate-100 hover:border-violet-400/60"
                }`}
              >
                <input
                  type="radio"
                  name={`exercise-${exercise.id}`}
                  value={opt.id}
                  checked={checked}
                  onChange={() => setSelectedId(opt.id)}
                  className="h-5 w-5 shrink-0 accent-violet-400"
                />
                <span className="text-slate-100">
                  <FractionText text={opt.label} />
                </span>
              </label>
            );
          })}
        </fieldset>

        <button
          type="submit"
          disabled={!selectedId || finished || loading}
          className="rt-btn-primary min-h-11 rounded-xl px-4 py-2 text-sm font-semibold disabled:cursor-not-allowed"
        >
          {loading ? "Checking..." : "Check"}
        </button>
      </form>

      <ErrorBanner message={error} />

      {result ? (
        <div
          aria-live="polite"
          className={`rounded-xl border p-3.5 text-sm space-y-1.5 ${
            result.correct
              ? "border-emerald-400/50 bg-emerald-950/60 text-emerald-100"
              : "border-amber-400/50 bg-amber-950/60 text-amber-100"
          }`}
        >
          <p className="font-semibold">
            {result.correct ? "Good thinking — that matches." : "Not quite."}
          </p>
          {result.hint ? (
            <p>
              <span className="font-semibold">Hint:</span> {result.hint}
            </p>
          ) : null}
          {result.explanation ? (
            <p>
              <FractionText text={result.explanation} />
            </p>
          ) : null}
          {result.correct_option_id ? (
            <p className="font-medium">
              Correct option:{" "}
              {exercise.options.find((o) => o.id === result.correct_option_id)?.label ??
                result.correct_option_id}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
