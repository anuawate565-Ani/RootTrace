import type { TraceResult } from "../lib/types";

export function TraceCard({ trace }: { trace: TraceResult }) {
  return (
    <div className="rounded border border-slate-300 bg-slate-50 p-3 space-y-2">
      <h4 className="text-sm font-semibold text-slate-900">Prerequisite path</h4>
      {trace.status === "reviewed_path" ? (
        <ol className="flex flex-wrap items-center gap-2 text-sm text-slate-900">
          {trace.steps.map((step, index) => (
            <li key={step.concept_id} className="inline-flex items-center gap-2">
              <span className="rounded bg-white px-2 py-1 border border-slate-300 font-medium">
                {step.concept_id}: {step.name}
              </span>
              {index < trace.steps.length - 1 ? <span aria-hidden="true">→</span> : null}
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm text-slate-800">{trace.message}</p>
      )}
    </div>
  );
}
