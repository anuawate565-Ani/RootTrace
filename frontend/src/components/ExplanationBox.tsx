import { EXPLANATION_WARNING_TEXT } from "../lib/copy";

interface ExplanationBoxProps {
  value: string;
  onChange: (val: string) => void;
  disabled?: boolean;
}

export function ExplanationBox({ value, onChange, disabled = false }: ExplanationBoxProps) {
  const maxLen = 500;
  return (
    <div className="space-y-2">
      <label htmlFor="explanation-input" className="block text-sm font-semibold text-slate-200">
        Explain your thinking (optional, English)
      </label>
      <p id="explanation-warning" className="text-xs text-slate-300">
        {EXPLANATION_WARNING_TEXT}
      </p>
      <textarea
        id="explanation-input"
        aria-describedby="explanation-warning explanation-counter"
        rows={3}
        maxLength={maxLen}
        disabled={disabled}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Write a short sentence about why you chose your answer..."
        className="w-full rounded-xl border border-slate-700 bg-slate-950/90 p-3.5 text-slate-50 placeholder:text-slate-400 focus:border-violet-400"
      />
      <div id="explanation-counter" className="text-right text-xs text-slate-300">
        {value.length} / {maxLen} characters
      </div>
    </div>
  );
}
