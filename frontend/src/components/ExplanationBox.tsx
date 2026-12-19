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
      <label htmlFor="explanation-input" className="block text-base font-semibold text-slate-900">
        Explain your thinking (optional, English)
      </label>
      <p id="explanation-warning" className="text-sm text-slate-700">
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
        className="w-full rounded-lg border-2 border-slate-300 bg-white p-3 text-slate-900 placeholder:text-slate-500 focus:border-blue-700"
      />
      <div id="explanation-counter" className="text-right text-sm text-slate-600">
        {value.length} / {maxLen} characters
      </div>
    </div>
  );
}
