import { highlight } from "../lib/highlight";
import type { Finding, HighlightSpan } from "../lib/types";
import { ExercisePanel } from "./ExercisePanel";
import { TraceCard } from "./TraceCard";

interface FindingCardProps {
  finding: Finding;
  explanationText: string | null;
  highlights: HighlightSpan[];
}

export function FindingCard({ finding, explanationText, highlights }: FindingCardProps) {
  const matchingSpans = highlights.filter((h) => h.misconception_id === finding.misconception_id);
  const segments =
    explanationText !== null ? highlight(explanationText, matchingSpans) : [];

  return (
    <article className="rounded-lg border-2 border-blue-700 bg-white p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-bold text-slate-900">{finding.name}</h3>
        <span className="rounded bg-blue-100 px-2.5 py-1 text-xs font-semibold text-blue-950">
          {finding.strength_label}
        </span>
      </div>

      {segments.length > 0 ? (
        <div className="rounded bg-slate-50 p-3 text-slate-900 border border-slate-200">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1">
            Your words
          </p>
          <p>
            {segments.map((seg, i) =>
              seg.highlighted ? (
                <mark key={i} className="rounded bg-amber-200 px-1 font-semibold text-slate-950">
                  {seg.text}
                </mark>
              ) : (
                <span key={i}>{seg.text}</span>
              )
            )}
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-800">
          Quoted words: <mark className="rounded bg-amber-200 px-1">{finding.quote}</mark>
        </p>
      )}

      <p className="text-slate-800">{finding.student_message}</p>

      <div className="text-sm text-slate-800">
        <span className="font-semibold">Idea to practise:</span>{" "}
        {finding.idea_to_practise.concept_id} — {finding.idea_to_practise.name}
      </div>

      <TraceCard trace={finding.trace} />

      <ExercisePanel exerciseId={finding.exercise_id} />
    </article>
  );
}
