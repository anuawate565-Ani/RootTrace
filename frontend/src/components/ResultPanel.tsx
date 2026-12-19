import { EXPLANATION_STATUS_LABELS, NOT_CONFIRMED_REASONS } from "../lib/copy";
import type { DiagnosisResponse, ItemOption } from "../lib/types";
import { FindingCard } from "./FindingCard";
import { NoticeList } from "./NoticeList";
import { PatternCheckList } from "./PatternCheckList";

interface ResultPanelProps {
  result: DiagnosisResponse;
  options: ItemOption[];
}

export function ResultPanel({ result, options }: ResultPanelProps) {
  if (result.explanation.status === "safety_stop" && result.safety_message) {
    return (
      <section
        aria-live="polite"
        aria-label="Safety message"
        className="rounded-lg border-2 border-red-700 bg-red-50 p-6 text-red-950 space-y-2"
      >
        <h2 className="text-xl font-bold">Please talk to a trusted adult</h2>
        <p>{result.safety_message}</p>
      </section>
    );
  }

  const correctLabel = result.correctness
    ? options.find((o) => o.id === result.correctness?.correct_option_id)?.label ??
      result.correctness.correct_option_id
    : null;

  return (
    <section
      aria-live="polite"
      aria-label="Diagnosis results"
      className="space-y-6 rounded-lg border border-slate-300 bg-white p-6"
    >
      {/* a. Correctness */}
      {result.correctness ? (
        <div
          className={`rounded-lg border p-4 ${
            result.correctness.is_correct
              ? "border-emerald-600 bg-emerald-50 text-emerald-950"
              : "border-amber-600 bg-amber-50 text-amber-950"
          }`}
        >
          <p className="text-lg font-bold">
            {result.correctness.is_correct ? "Your answer is correct." : "Not quite."}
          </p>
          <p className="text-sm mt-1">
            Correct option: <span className="font-semibold">{correctLabel}</span>
          </p>
        </div>
      ) : null}

      {/* b. Explanation status */}
      <div className="text-sm text-slate-700">
        <span className="font-semibold">Explanation status:</span>{" "}
        {EXPLANATION_STATUS_LABELS[result.explanation.status] ?? result.explanation.status}
      </div>

      <NoticeList notices={result.notices} />

      {/* c. Findings */}
      {result.findings.length > 0 ? (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-slate-900">What your explanation showed</h2>
          {result.findings.map((finding) => (
            <FindingCard
              key={finding.misconception_id}
              finding={finding}
              explanationText={result.explanation.text}
              highlights={result.explanation.highlights}
            />
          ))}
        </div>
      ) : null}

      {/* d. Pattern checks */}
      <PatternCheckList checks={result.pattern_checks} />

      {/* g. How RootTrace decided */}
      {result.not_confirmed.length > 0 ? (
        <section aria-label="How RootTrace decided" className="space-y-2 border-t pt-4">
          <h3 className="text-base font-semibold text-slate-900">How RootTrace decided</h3>
          <ul className="space-y-2 text-sm text-slate-800">
            {result.not_confirmed.map((item) => (
              <li key={item.misconception_id} className="rounded bg-slate-50 p-3 border">
                <span className="font-semibold">{item.misconception_id}:</span>{" "}
                {NOT_CONFIRMED_REASONS[item.reason] ?? item.reason}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </section>
  );
}
