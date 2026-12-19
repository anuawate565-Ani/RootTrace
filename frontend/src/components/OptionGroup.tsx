import type { ItemOption } from "../lib/types";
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
      <legend className="text-base font-semibold text-slate-900">{legend}</legend>
      <div className="space-y-2">
        {options.map((opt) => {
          const checked = selectedId === opt.id;
          return (
            <label
              key={opt.id}
              className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border-2 p-3 transition-colors ${
                checked
                  ? "border-blue-700 bg-blue-50"
                  : "border-slate-300 bg-white hover:border-slate-500"
              }`}
            >
              <input
                type="radio"
                name={name}
                value={opt.id}
                checked={checked}
                onChange={() => onChange(opt.id)}
                className="h-5 w-5 accent-blue-700"
              />
              <div className="flex flex-1 flex-col gap-2">
                <span className="font-medium text-slate-900">{opt.label}</span>
                {opt.visual ? <FractionVisual visual={opt.visual} /> : null}
              </div>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
