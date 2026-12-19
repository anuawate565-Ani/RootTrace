import { useEffect, useState } from "react";
import { fetchExercise, mapErrorMessage, submitExerciseAttempt } from "../lib/api";
import { DRAFT_BADGE_TEXT } from "../lib/copy";
import type { ExerciseAttemptResult, ExerciseView } from "../lib/types";
import { ErrorBanner } from "./ErrorBanner";
import { FractionVisual } from "./FractionVisual";

export function ExercisePanel({ exerciseId }: { exerciseId: string }) {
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
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  if (error && !exercise) return <ErrorBanner message={error} />;
  if (!exercise) return <p className="text-sm text-slate-600">Loading practice exercise...</p>;

  return (
    <div className="rounded-lg border border-slate-300 bg-slate-50 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-base font-bold text-slate-900">Practice: {exercise.title}</h4>
        {exercise.status === "draft" ? (
          <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900">
            {DRAFT_BADGE_TEXT}
          </span>
        ) : null}
      </div>

      <p className="text-slate-900">{exercise.prompt}</p>
      {exercise.visual ? <FractionVisual visual={exercise.visual} /> : null}

      <form onSubmit={handleCheck} className="space-y-3">
        <fieldset className="space-y-2" disabled={finished || loading}>
          <legend className="sr-only">{exercise.title} options</legend>
          {exercise.options.map((opt) => (
            <label
              key={opt.id}
              className="flex min-h-11 cursor-pointer items-center gap-3 rounded border border-slate-300 bg-white p-2.5"
            >
              <input
                type="radio"
                name={`exercise-${exercise.id}`}
                value={opt.id}
                checked={selectedId === opt.id}
                onChange={() => setSelectedId(opt.id)}
                className="h-5 w-5 accent-blue-700"
              />
              <span className="text-slate-900">{opt.label}</span>
            </label>
          ))}
        </fieldset>

        <button
          type="submit"
          disabled={!selectedId || finished || loading}
          className="min-h-11 rounded bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400"
        >
          {loading ? "Checking..." : "Check"}
        </button>
      </form>

      <ErrorBanner message={error} />

      {result ? (
        <div
          aria-live="polite"
          className={`rounded border p-3 text-sm ${
            result.correct
              ? "border-emerald-600 bg-emerald-50 text-emerald-950"
              : "border-amber-600 bg-amber-50 text-amber-950"
          }`}
        >
          <p className="font-semibold">
            {result.correct ? "Good thinking — that matches." : "Not quite."}
          </p>
          {result.hint ? <p className="mt-1">Hint: {result.hint}</p> : null}
          {result.explanation ? <p className="mt-1">{result.explanation}</p> : null}
          {result.correct_option_id ? (
            <p className="mt-1 font-medium">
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
