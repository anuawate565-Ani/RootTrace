import type { ItemOption } from "../lib/types";
import { FractionText } from "./FractionText";
import { FractionVisual } from "./FractionVisual";

interface OptionGroupProps {
  name: string;
  legend: string;
  options: ItemOption[];
  selectedId: string;
  onChange: (id: string) => void;
  disabled?: boolean;
}

export function OptionGroup({
  name,
  legend,
  options,
  selectedId,
  onChange,
  disabled = false,
}: OptionGroupProps) {
  return (
    <fieldset className="space-y-3" disabled={disabled}>
      <legend className="text-sm font-semibold text-slate-200">{legend}</legend>
      <div className="space-y-2.5">
        {options.map((opt) => {
          const checked = selectedId === opt.id;
          return (
            <label
              key={opt.id}
              className={`flex min-h-12 cursor-pointer items-center gap-3.5 rounded-xl border px-4 py-3 transition-colors ${
                checked
                  ? "border-violet-400 bg-violet-950/50 text-white shadow-sm"
                  : "border-slate-700/80 bg-slate-900/75 text-slate-100 hover:border-violet-400/60 hover:bg-slate-900"
              }`}
            >
              <input
                type="radio"
                name={name}
                value={opt.id}
                checked={checked}
                onChange={() => onChange(opt.id)}
                className="h-5 w-5 shrink-0 accent-violet-400"
              />
              <div className="flex flex-1 flex-col gap-2">
                <span className="font-medium text-white">
                  <FractionText text={opt.label} />
                </span>
                {opt.visual ? <FractionVisual visual={opt.visual} /> : null}
              </div>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
