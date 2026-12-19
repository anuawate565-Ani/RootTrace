import { EXPLANATION_STATUS_LABELS, NOT_CONFIRMED_REASONS } from "../lib/copy";
import type { DiagnosisResponse, ItemOption } from "../lib/types";
import { FindingCard } from "./FindingCard";
import { FractionText } from "./FractionText";
import { AlertTriangleIcon, CheckCircleIcon, ShieldIcon } from "./Icons";
import { NoticeList } from "./NoticeList";
import { PatternCheckList } from "./PatternCheckList";
import { StatusBadge } from "./StatusBadge";

interface ResultPanelProps {
  result: DiagnosisResponse;
  options: ItemOption[];
  submittedMode?: "choose" | "type";
  submittedReasoningSelected?: boolean;
  onSwitchToTypeMode?: () => void;
  onExerciseAttempt?: () => void;
}

export function ResultPanel({
  result,
  options,
  submittedMode = "type",
  submittedReasoningSelected = false,
  onSwitchToTypeMode,
  onExerciseAttempt,
}: ResultPanelProps) {
  if (result.explanation.status === "safety_stop" && result.safety_message) {
    return (
      <section
        aria-live="polite"
        aria-label="Safety message"
        className="rounded-2xl border-2 border-rose-400 bg-rose-950/85 p-6 text-rose-50 space-y-3"
      >
        <h2 className="text-xl font-bold flex items-center gap-2.5">
          <ShieldIcon className="h-6 w-6 text-rose-300 shrink-0" />
          <span>Please talk to a trusted adult</span>
        </h2>
        <p className="leading-relaxed">{result.safety_message}</p>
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
      className="rt-card space-y-5 rounded-2xl p-5 sm:p-6"
    >
      {/* 1. Correctness */}
      {result.correctness ? (
        <div
          className={`flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4 ${
            result.correctness.is_correct
              ? "border-emerald-400/50 bg-emerald-950/55 text-emerald-50"
              : "border-amber-400/50 bg-amber-950/55 text-amber-50"
          }`}
        >
          <div className="flex items-start gap-3">
            {result.correctness.is_correct ? (
              <CheckCircleIcon className="h-6 w-6 shrink-0 text-emerald-300 mt-0.5" />
            ) : (
              <AlertTriangleIcon className="h-6 w-6 shrink-0 text-amber-300 mt-0.5" />
            )}
            <div>
              <p className="text-lg font-bold">
                {result.correctness.is_correct ? "Your answer is correct." : "Not quite."}
              </p>
              <p className="text-sm mt-1 text-slate-100">
                Correct option:{" "}
                <span className="inline-flex items-center rounded-lg border border-white/20 bg-slate-950/60 px-2.5 py-0.5 font-semibold">
                  <FractionText text={correctLabel ?? ""} />
                </span>
              </p>
            </div>
          </div>
        </div>
      ) : null}

      {/* 2. Explanation status */}
      {(() => {
        const isReasoningSelected =
          result.explanation.status === "not_provided" &&
          submittedMode === "choose" &&
          submittedReasoningSelected;
        const statusLabel = isReasoningSelected
          ? "Reasoning option selected"
          : (EXPLANATION_STATUS_LABELS[result.explanation.status] ?? result.explanation.status);
        const badgeTone =
          result.explanation.status === "analysed" || isReasoningSelected ? "violet" : "slate";

        return (
          <div className="rounded-xl border border-slate-700/80 bg-slate-950/70 px-4 py-3 text-sm space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-slate-200">Explanation status</span>
              <StatusBadge tone={badgeTone}>{statusLabel}</StatusBadge>
            </div>
            {isReasoningSelected ? (
              <p className="text-xs text-slate-300 leading-relaxed">
                Your selected option records how you described your thinking. To check your
                reasoning using evidence, write an explanation in your own words.
              </p>
            ) : null}
          </div>
        );
      })()}

      {/* 8. Privacy and limitation notices */}
      <NoticeList notices={result.notices} />

      {/* 3. Evidence-supported findings (with 5. trace and 6. exercise) */}
      {result.findings.length > 0 ? (
        <div className="space-y-4">
          <div className="space-y-1">
            <h2 className="text-lg font-bold text-white">We found a possible misconception</h2>
            <p className="text-sm text-slate-300">
              Your explanation contains a clue that may be connected to this concept. Let&apos;s
              explore the prerequisite idea.
            </p>
          </div>
          {result.findings.map((finding) => (
            <FindingCard
              key={finding.misconception_id}
              finding={finding}
              explanationText={result.explanation.text}
              highlights={result.explanation.highlights}
              onExerciseAttempt={onExerciseAttempt}
            />
          ))}
        </div>
      ) : null}

      {/* 4. Tentative pattern checks (visually distinct) */}
      <PatternCheckList
        checks={result.pattern_checks}
        isSelectionMode={submittedMode === "choose"}
        onSwitchToTypeMode={onSwitchToTypeMode}
      />

      {/* Selection mode with neither findings nor pattern checks */}
      {submittedMode === "choose" &&
      result.findings.length === 0 &&
      result.pattern_checks.length === 0 ? (
        <section
          aria-label="More reasoning prompt"
          className="rounded-xl border border-indigo-400/40 bg-indigo-950/35 p-4 space-y-2.5 text-sm text-slate-100"
        >
          <h3 className="text-base font-semibold text-white">
            We need a little more reasoning
          </h3>
          <p className="text-slate-200 leading-relaxed">
            Your selected option does not provide enough evidence to identify a possible
            misconception. Try explaining your thinking in your own words.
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
        </section>
      ) : null}

      {/* 7. How RootTrace decided */}
      {result.not_confirmed.length > 0 ? (
        <section
          aria-label="How RootTrace decided"
          className="space-y-2.5 border-t border-slate-800 pt-4"
        >
          <h3 className="text-base font-semibold text-white">How RootTrace decided</h3>
          <ul className="space-y-2 text-sm text-slate-200">
            {result.not_confirmed.map((item) => (
              <li
                key={item.misconception_id}
                className="rounded-xl border border-slate-700/80 bg-slate-950/70 p-3.5"
              >
                <span className="font-semibold text-violet-200">{item.misconception_id}:</span>{" "}
                {NOT_CONFIRMED_REASONS[item.reason] ?? item.reason}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </section>
  );
}
