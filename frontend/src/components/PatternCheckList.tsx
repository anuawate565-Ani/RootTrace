import type { PatternCheck } from "../lib/types";
import { LayersIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";

interface PatternCheckListProps {
  checks: PatternCheck[];
  isSelectionMode?: boolean;
  onSwitchToTypeMode?: () => void;
}

export function PatternCheckList({
  checks,
  isSelectionMode = false,
  onSwitchToTypeMode,
}: PatternCheckListProps) {
  if (checks.length === 0) return null;
  return (
    <section aria-label="Pattern checks" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-white flex items-center gap-2">
          <LayersIcon className="h-5 w-5 text-indigo-300 shrink-0" />
          <span>
            {isSelectionMode ? "Your answer suggests a possible pattern" : "Pattern check"}
          </span>
        </h3>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge tone="indigo">Pattern check</StatusBadge>
          <StatusBadge tone="amber">Not confirmed yet</StatusBadge>
        </div>
      </div>

      {isSelectionMode ? (
        <div className="rounded-xl border border-amber-400/40 bg-amber-950/35 p-4 space-y-2.5 text-sm text-slate-100">
          <p className="font-medium text-amber-100">
            Your selected reasoning gives us a clue, but it does not confirm how you understood
            the concept.
          </p>
          <p className="text-slate-200 leading-relaxed">
            To explore this further, write a sentence in your own words explaining why you chose
            this answer. RootTrace needs evidence from your explanation before it can identify a
            possible misconception.
          </p>
          {onSwitchToTypeMode ? (
            <div className="pt-1">
              <button
                type="button"
                onClick={onSwitchToTypeMode}
                className="rt-btn-primary min-h-11 rounded-xl px-4 py-2 text-sm font-semibold"
              >
                Write in your own words
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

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
