import type { TraceResult } from "../lib/types";
import { StatusBadge } from "./StatusBadge";

export function TraceCard({ trace }: { trace: TraceResult }) {
  return (
    <div className="rounded-xl border border-slate-700/80 bg-slate-950/75 p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-100">Prerequisite path</h4>
        {trace.status === "reviewed_path" ? (
          <StatusBadge tone="emerald">Human-reviewed path</StatusBadge>
        ) : trace.status === "not_needed" ? (
          <StatusBadge tone="slate">Starting concept</StatusBadge>
        ) : (
          <StatusBadge tone="amber">Not yet reviewed</StatusBadge>
        )}
      </div>
      {trace.status === "reviewed_path" ? (
        <ol className="flex flex-wrap items-center gap-2 text-sm text-slate-100">
          {trace.steps.map((step, index) => (
            <li key={step.concept_id} className="inline-flex items-center gap-2">
              <span className="rounded-lg border border-emerald-400/40 bg-emerald-950/50 px-2.5 py-1 font-medium text-emerald-100">
                {step.concept_id}: {step.name}
              </span>
              {index < trace.steps.length - 1 ? (
                <span aria-hidden="true" className="text-slate-400">
                  →
                </span>
              ) : null}
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm text-slate-200">{trace.message}</p>
      )}
    </div>
  );
}
