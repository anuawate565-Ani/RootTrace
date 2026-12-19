import type { PatternCheck } from "../lib/types";
import { LayersIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";

export function PatternCheckList({ checks }: { checks: PatternCheck[] }) {
  if (checks.length === 0) return null;
  return (
    <section aria-label="Pattern checks" className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-white flex items-center gap-2">
          <LayersIcon className="h-5 w-5 text-indigo-300" />
          <span>Pattern check</span>
        </h3>
        <StatusBadge tone="indigo">Unconfirmed · Needs explanation</StatusBadge>
      </div>
      <ul className="space-y-2.5">
        {checks.map((pc) => (
          <li
            key={pc.misconception_id}
            className="rounded-xl border border-dashed border-indigo-400/50 bg-indigo-950/35 p-4 text-slate-100 space-y-1.5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-indigo-100">{pc.name}</p>
              <StatusBadge tone="slate">{pc.misconception_id}</StatusBadge>
            </div>
            <p className="text-sm text-slate-200">{pc.message}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
