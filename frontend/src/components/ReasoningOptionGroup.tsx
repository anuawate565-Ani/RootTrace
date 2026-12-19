import type { ReasoningOption } from "../lib/types";
import { FractionText } from "./FractionText";

interface ReasoningOptionGroupProps {
  itemId: string;
  options: ReasoningOption[];
  selectedId: string;
  onChange: (id: string) => void;
  disabled?: boolean;
}

export function ReasoningOptionGroup({
  itemId,
  options,
  selectedId,
  onChange,
  disabled = false,
}: ReasoningOptionGroupProps) {
  return (
    <fieldset className="space-y-2.5" disabled={disabled}>
      <legend className="text-sm font-semibold text-slate-200">
        Choose what matches your thinking (optional)
      </legend>
      <p className="text-xs text-slate-300">
        Picking an option checks your answer only. Switch to Type explanation to test your own
        written words.
      </p>
      <div className="space-y-2">
        {options.map((opt) => {
          const checked = selectedId === opt.id;
          return (
            <label
              key={opt.id}
              className={`flex min-h-11 cursor-pointer items-start gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition-colors ${
                checked
                  ? "border-violet-400 bg-violet-950/50 text-white shadow-sm"
                  : "border-slate-700/80 bg-slate-900/75 text-slate-100 hover:border-violet-400/60 hover:bg-slate-900"
              }`}
            >
              <input
                type="radio"
                name={`reasoning-${itemId}`}
                value={opt.id}
                checked={checked}
                onChange={() => onChange(opt.id)}
                className="mt-0.5 h-4 w-4 shrink-0 accent-violet-400"
              />
              <span className="leading-snug">
                <FractionText text={opt.label} />
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
