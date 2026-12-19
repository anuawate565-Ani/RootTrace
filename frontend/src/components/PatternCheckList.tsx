import type { PatternCheck } from "../lib/types";

export function PatternCheckList({ checks }: { checks: PatternCheck[] }) {
  if (checks.length === 0) return null;
  return (
    <section aria-label="Pattern checks" className="space-y-2">
      <h3 className="text-lg font-semibold text-slate-900">Pattern check</h3>
      <ul className="space-y-2">
        {checks.map((pc) => (
          <li
            key={pc.misconception_id}
            className="rounded-lg border border-amber-400 bg-amber-50 p-4 text-slate-900"
          >
            <p className="font-semibold">{pc.name}</p>
            <p className="text-sm text-slate-800">{pc.message}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
