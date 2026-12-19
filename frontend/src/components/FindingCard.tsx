import { highlight } from "../lib/highlight";
import type { Finding, HighlightSpan } from "../lib/types";
import { ExercisePanel } from "./ExercisePanel";
import { FractionText } from "./FractionText";
import { TargetIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";
import { TraceCard } from "./TraceCard";

interface FindingCardProps {
  finding: Finding;
  explanationText: string | null;
  highlights: HighlightSpan[];
  onExerciseAttempt?: () => void;
}

export function FindingCard({
  finding,
  explanationText,
  highlights,
  onExerciseAttempt,
}: FindingCardProps) {
  const matchingSpans = highlights.filter((h) => h.misconception_id === finding.misconception_id);
  const segments = explanationText !== null ? highlight(explanationText, matchingSpans) : [];

  return (
    <article className="rounded-2xl border border-violet-400/50 bg-slate-900/90 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-bold text-white flex items-center gap-2">
          <TargetIcon className="h-5 w-5 text-violet-300 shrink-0" />
          <span>{finding.name}</span>
        </h3>
        <StatusBadge tone="violet">{finding.strength_label}</StatusBadge>
      </div>

      {segments.length > 0 ? (
        <div className="rounded-xl border border-slate-700 bg-slate-950/90 p-3.5 text-slate-100">
          <p className="text-xs font-semibold uppercase tracking-wider text-violet-300 mb-1.5">
            Exact words quoted from your explanation
          </p>
          <p className="leading-relaxed">
            {segments.map((seg, i) =>
              seg.highlighted ? (
                <mark
                  key={i}
                  className="rounded bg-amber-300 px-1.5 py-0.5 font-semibold text-slate-950"
                >
                  {seg.text}
                </mark>
              ) : (
                <span key={i}>{seg.text}</span>
              )
            )}
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-200">
          Quoted words:{" "}
          <mark className="rounded bg-amber-300 px-1.5 py-0.5 font-semibold text-slate-950">
            {finding.quote}
          </mark>
        </p>
      )}

      <p className="text-slate-100">
        <FractionText text={finding.student_message} />
      </p>

      <div className="rounded-xl border border-indigo-500/30 bg-indigo-950/40 px-3.5 py-2.5 text-sm text-indigo-100">
        <span className="font-semibold">Idea to practise:</span>{" "}
        {finding.idea_to_practise.concept_id} — {finding.idea_to_practise.name}
      </div>

      <TraceCard trace={finding.trace} />

      <ExercisePanel exerciseId={finding.exercise_id} onExerciseAttempt={onExerciseAttempt} />
    </article>
  );
}
