import { useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ErrorState, LoadingState } from "../../components/FeedbackStates";
import { StatusBadge } from "../../components/StatusBadge";
import { mapErrorMessage } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { useI18n } from "../../lib/i18n";
import {
  catalogApi,
  type CatalogDiagnosisResult,
  type CatalogExerciseView,
  type CatalogQuestionDetail,
  type LatestAttemptData,
} from "../../lib/platformApi";
import {
  createVoiceSession,
  getVoiceLanguageNotice,
  hasDevanagariScript,
  isVoiceSupported,
  mapVoiceErrorMessage,
  type SpeechRecognitionLike,
} from "../../lib/voice";

function renderHighlightedExplanation(
  text: string,
  highlights: { start: number; end: number; misconception_id: string }[]
) {
  if (!highlights.length) return text;
  const sorted = [...highlights]
    .filter((h) => h.start >= 0 && h.end > h.start && h.end <= text.length)
    .sort((a, b) => a.start - b.start);
  const parts: React.ReactNode[] = [];
  let cursor = 0;
  for (let i = 0; i < sorted.length; i++) {
    const h = sorted[i];
    if (h.start < cursor) continue;
    if (h.start > cursor) {
      parts.push(<span key={`t-${i}`}>{text.slice(cursor, h.start)}</span>);
    }
    parts.push(
      <mark
        key={`m-${i}`}
        title={h.misconception_id}
        className="rounded bg-amber-500/35 px-1 py-0.5 text-amber-50"
      >
        {text.slice(h.start, h.end)}
      </mark>
    );
    cursor = h.end;
  }
  if (cursor < text.length) {
    parts.push(<span key="tail">{text.slice(cursor)}</span>);
  }
  return parts;
}

export function CatalogQuestionPage() {
  const { code } = useParams<{ code: string }>();
  const [params] = useSearchParams();
  const assignmentId = params.get("assignmentId") ? Number(params.get("assignmentId")) : null;
  const { user } = useAuth();
  const { language, t } = useI18n();

  const [question, setQuestion] = useState<CatalogQuestionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedKey, setSelectedKey] = useState("");
  const [explMode, setExplMode] = useState<"choose" | "type">("type");
  const [selectedReasoningId, setSelectedReasoningId] = useState("");
  const [explanation, setExplanation] = useState("");
  const [inputMode, setInputMode] = useState<"text" | "voice_transcript">("text");
  const [showHint, setShowHint] = useState(false);

  const [listening, setListening] = useState(false);
  const [voiceMsg, setVoiceMsg] = useState<string | null>(null);
  const voiceRef = useRef<SpeechRecognitionLike | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<CatalogDiagnosisResult | null>(null);
  const [savedAttempt, setSavedAttempt] = useState<LatestAttemptData | null>(null);

  const [exercise, setExercise] = useState<CatalogExerciseView | null>(null);
  const [exChoice, setExChoice] = useState("");
  const [exAttempt, setExAttempt] = useState<1 | 2>(1);
  const [exFeedback, setExFeedback] = useState<{
    correct: boolean;
    hint: string | null;
    explanation: string | null;
    correct_option_key: string | null;
  } | null>(null);

  function stopActiveVoice() {
    const active = voiceRef.current;
    voiceRef.current = null;
    if (active) {
      try {
        if (active.abort) active.abort();
        else active.stop();
      } catch {
        // ignore teardown errors
      }
    }
    setListening(false);
  }

  useEffect(() => {
    return () => {
      stopActiveVoice();
    };
  }, []);

  useEffect(() => {
    if (!code) return;
    let cancelled = false;
    stopActiveVoice();
    setLoading(true);
    setError(null);
    setResult(null);
    setSavedAttempt(null);
    setExercise(null);
    setExFeedback(null);
    setSelectedKey("");
    setExplanation("");
    setSelectedReasoningId("");
    setVoiceMsg(null);
    setShowHint(false);
    catalogApi
      .question(code)
      .then((q) => {
        if (cancelled) return;
        setQuestion(q);
        setExplMode(q.reasoning_options.length > 0 ? "choose" : "type");
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(mapErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [code]);

  useEffect(() => {
    if (!code || user?.role !== "student") {
      setSavedAttempt(null);
      return;
    }
    let cancelled = false;
    catalogApi
      .latestAttempt(code)
      .then((att) => {
        if (!cancelled) setSavedAttempt(att);
      })
      .catch(() => {
        if (!cancelled) setSavedAttempt(null);
      });
    return () => {
      cancelled = true;
    };
  }, [code, user?.id, user?.role]);

  useEffect(() => {
    if (result?.recommended_exercise_code) {
      let cancelled = false;
      void catalogApi
        .exercise(result.recommended_exercise_code)
        .then((ex) => {
          if (cancelled) return;
          setExercise(ex);
          setExChoice("");
          setExAttempt(1);
          setExFeedback(null);
        })
        .catch(() => {
          if (!cancelled) setExercise(null);
        });
      return () => {
        cancelled = true;
      };
    }
    setExercise(null);
    return undefined;
  }, [result?.diagnosis_result_id, result?.recommended_exercise_code]);

  function toggleVoice() {
    if (listening || voiceRef.current) {
      stopActiveVoice();
      return;
    }
    if (!isVoiceSupported()) {
      setVoiceMsg(t("voice.unavailable"));
      return;
    }
    setVoiceMsg(null);
    const session = createVoiceSession(
      language,
      (transcript) => {
        setExplMode("type");
        setSelectedReasoningId("");
        setExplanation(transcript.slice(0, 500));
        setInputMode("voice_transcript");
      },
      (msg) => {
        setVoiceMsg(msg);
        setListening(false);
        voiceRef.current = null;
      },
      () => {
        setListening(false);
        voiceRef.current = null;
      }
    );
    if (session) {
      voiceRef.current = session;
      setListening(true);
      try {
        session.start();
      } catch {
        setVoiceMsg(mapVoiceErrorMessage("audio-capture"));
        setListening(false);
        voiceRef.current = null;
      }
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question || !selectedKey || submitting) return;
    stopActiveVoice();
    setSubmitting(true);
    setError(null);
    // Clear previous result immediately so stale feedback never appears during submission
    setResult(null);
    setSavedAttempt(null);
    try {
      const res = await catalogApi.submitAttempt(question.code, {
        selected_option_key: selectedKey,
        explanation: explMode === "type" && explanation.trim() ? explanation : null,
        reasoning_option_id: explMode === "choose" && selectedReasoningId ? selectedReasoningId : null,
        input_mode: explMode === "type" ? inputMode : selectedReasoningId ? "option" : "none",
        assignment_id: assignmentId,
      });
      if (res.explanation.status === "safety_stop") {
        // Never retain safety-stopped input locally in browser state
        setExplanation("");
        setSelectedReasoningId("");
      }
      setResult(res);
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleExerciseSubmit() {
    if (!exercise || !exChoice) return;
    setError(null);
    try {
      const res = await catalogApi.submitExercise(exercise.code, {
        option_key: exChoice,
        attempt: exAttempt,
        diagnosis_result_id: result?.diagnosis_result_id ?? null,
      });
      setExFeedback(res);
      if (!res.correct && exAttempt === 1) {
        setExAttempt(2);
      }
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    }
  }

  if (loading) return <LoadingState message="Loading question..." />;
  if (error && !question) return <ErrorState message={error} />;
  if (!question) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          to="/student"
          className="min-h-10 inline-flex items-center text-sm text-violet-300 no-underline hover:text-white"
        >
          ← Back to Student Hub
        </Link>
        <div className="flex flex-wrap gap-2">
          <StatusBadge tone="indigo">
            Class {question.grade_level} · {question.topic_title}
          </StatusBadge>
          <StatusBadge tone="amber">Draft: awaiting educator review</StatusBadge>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleSubmit} className="rt-card lg:col-span-6 rounded-2xl p-6 space-y-5">
          <div className="space-y-2">
            <span className="text-xs font-semibold text-violet-300">
              {question.code} · {question.difficulty}
            </span>
            <h1 className="text-2xl font-bold text-white leading-snug">{question.stem}</h1>
          </div>

          <fieldset className="space-y-2.5">
            <legend className="text-sm font-semibold text-slate-200">Choose your answer</legend>
            {question.options.map((opt) => (
              <label
                key={opt.key}
                className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border px-4 py-3 ${
                  selectedKey === opt.key
                    ? "border-violet-400 bg-violet-950/60 text-white"
                    : "border-slate-700 bg-slate-900/70 text-slate-200"
                }`}
              >
                <input
                  type="radio"
                  name={`q-${question.code}`}
                  value={opt.key}
                  checked={selectedKey === opt.key}
                  onChange={() => {
                    setSelectedKey(opt.key);
                    setResult(null);
                  }}
                  className="h-4 w-4 accent-violet-500"
                />
                <span>{opt.label}</span>
              </label>
            ))}
          </fieldset>

          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-sm font-semibold text-slate-200">Explain your thinking</span>
              {question.reasoning_options.length > 0 ? (
                <div className="flex gap-1.5" role="group" aria-label="Explanation input mode">
                  <button
                    type="button"
                    aria-pressed={explMode === "choose"}
                    onClick={() => {
                      stopActiveVoice();
                      setExplMode("choose");
                      setExplanation("");
                      setVoiceMsg(null);
                      setResult(null);
                    }}
                    className={`min-h-8 rounded-lg px-2.5 text-xs ${explMode === "choose" ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}
                  >
                    Choose option
                  </button>
                  <button
                    type="button"
                    aria-pressed={explMode === "type"}
                    onClick={() => {
                      setExplMode("type");
                      setSelectedReasoningId("");
                      setVoiceMsg(null);
                      setResult(null);
                    }}
                    className={`min-h-8 rounded-lg px-2.5 text-xs ${explMode === "type" ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}
                  >
                    Type / Speak
                  </button>
                </div>
              ) : null}
            </div>

            {explMode === "choose" && question.reasoning_options.length > 0 ? (
              <div className="space-y-2">
                {question.reasoning_options.map((ro) => (
                  <label
                    key={ro.id}
                    className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-xs ${
                      selectedReasoningId === ro.id
                        ? "border-teal-400 bg-teal-950/40 text-white"
                        : "border-slate-700 bg-slate-900/60 text-slate-200"
                    }`}
                  >
                    <input
                      type="radio"
                      name="reasoning"
                      checked={selectedReasoningId === ro.id}
                      onChange={() => setSelectedReasoningId(ro.id)}
                      className="accent-teal-400"
                    />
                    <span>{ro.label}</span>
                  </label>
                ))}
              </div>
            ) : (
              <div className="space-y-2">
                <textarea
                  aria-label="Your explanation"
                  rows={3}
                  maxLength={500}
                  value={explanation}
                  onChange={(e) => {
                    setExplanation(e.target.value);
                    setInputMode("text");
                  }}
                  placeholder="Why did you choose this answer? Please don't write personal details."
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
                />
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <button
                    type="button"
                    onClick={toggleVoice}
                    className="min-h-9 rounded-lg border border-teal-400/50 bg-teal-950/60 px-3 text-teal-100"
                  >
                    {listening ? t("voice.stop") : t("voice.start")}
                  </button>
                  <span className="text-slate-400">{explanation.length} / 500</span>
                </div>
                {getVoiceLanguageNotice(language) ? (
                  <p className="rounded-lg border border-amber-400/40 bg-amber-950/35 p-2 text-xs text-amber-100">
                    {getVoiceLanguageNotice(language)}
                  </p>
                ) : null}
                {hasDevanagariScript(explanation) ? (
                  <p className="rounded-lg border border-sky-400/40 bg-sky-950/35 p-2 text-xs text-sky-100">
                    Devanagari script detected. Your text stays in this box for you to edit or
                    translate into English — automated misconception analysis currently supports
                    English only.
                  </p>
                ) : null}
                {voiceMsg ? (
                  <p
                    role="status"
                    className="rounded-lg border border-amber-400/40 bg-amber-950/35 p-2 text-xs text-amber-100"
                  >
                    {voiceMsg}
                  </p>
                ) : null}
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button
              type="submit"
              disabled={!selectedKey || submitting}
              className="rt-btn-primary min-h-11 rounded-xl px-5 font-semibold"
            >
              {submitting ? "Checking..." : "Check my answer"}
            </button>
            <button
              type="button"
              onClick={() => setShowHint((v) => !v)}
              className="min-h-11 rounded-xl border border-slate-600 px-4 text-sm text-slate-200"
            >
              {showHint ? "Hide hint" : "Show hint"}
            </button>
            {question.visual_model_key ? (
              <Link
                to={`/visuals?model=${question.visual_model_key}`}
                className="min-h-11 inline-flex items-center rounded-xl border border-teal-400/50 px-4 text-sm text-teal-100 no-underline"
              >
                Explore Visual
              </Link>
            ) : null}
          </div>

          {showHint ? (
            <div className="rounded-xl border border-teal-500/40 bg-teal-950/40 p-3 text-xs text-teal-100">
              Hint: {question.hint}
            </div>
          ) : null}
        </form>

        <section className="lg:col-span-6 space-y-4">
          {error && !result ? (
            <div
              role="alert"
              className="rounded-2xl border border-rose-400/50 bg-rose-950/50 p-4 text-sm text-rose-100"
            >
              {error}
            </div>
          ) : null}

          {!result && savedAttempt && savedAttempt.explanation.status !== "safety_stop" ? (
            <div
              aria-label="Latest saved attempt"
              className="rt-card rounded-2xl border-slate-700 p-5 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Latest saved attempt #{savedAttempt.attempt_id}
                </span>
                <span className="text-xs text-slate-400">
                  {new Date(savedAttempt.created_at).toLocaleString()}
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge tone={savedAttempt.is_correct ? "green" : "amber"}>
                  {savedAttempt.is_correct ? "Correct" : "Not quite"}
                </StatusBadge>
                <StatusBadge tone="indigo">
                  {savedAttempt.outcome.replace(/_/g, " ")}
                </StatusBadge>
              </div>
              <div className="rounded-xl border border-slate-700/80 bg-slate-950/75 p-3 space-y-1 text-xs">
                <p className="font-semibold text-slate-200">Your submitted explanation</p>
                <p className="text-slate-100">
                  {savedAttempt.explanation.text ?? "No written explanation was provided."}
                </p>
              </div>
              {savedAttempt.solution_explanation ? (
                <div className="rounded-xl border border-teal-500/30 bg-teal-950/25 p-3 space-y-1 text-xs">
                  <p className="font-semibold text-teal-200">Suggested solution</p>
                  <p className="text-slate-200">{savedAttempt.solution_explanation}</p>
                </div>
              ) : null}
            </div>
          ) : null}

          {!result ? (
            <div className="rt-card rounded-2xl p-6 text-sm text-slate-300 space-y-2">
              <h2 className="text-lg font-semibold text-white">
                Evidence-first feedback appears here
              </h2>
              <p>
                RootTrace checks exact answers first and only identifies a possible misconception
                when supported by words in your explanation.
              </p>
            </div>
          ) : result.safety_message ? (
            <div
              role="alert"
              aria-label="Safety support message"
              className="rt-card rounded-2xl border-amber-400 p-6 space-y-3 text-amber-100"
            >
              <h2 className="text-lg font-bold">Support message</h2>
              <p className="text-sm">{result.safety_message}</p>
            </div>
          ) : (
            <div className="rt-card rounded-2xl p-6 space-y-4" aria-live="polite">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <StatusBadge tone={result.is_correct ? "green" : "amber"}>
                  {result.is_correct ? "Correct" : "Not quite"}
                </StatusBadge>
                <div className="flex flex-wrap gap-1.5">
                  <StatusBadge tone="indigo">{result.outcome.replace(/_/g, " ")}</StatusBadge>
                  <StatusBadge tone="teal">
                    Label: {result.confidence_label.replace(/_/g, " ")}
                  </StatusBadge>
                </div>
              </div>

              <p className="text-sm font-semibold text-white">{result.summary_message}</p>

              {/* Student's own explanation — ALWAYS kept separate from system solution */}
              <div
                aria-label="Your submitted explanation"
                className="rounded-xl border border-slate-700/80 bg-slate-950/80 p-3.5 space-y-1.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-white">Your submitted explanation</span>
                  <StatusBadge tone={result.explanation.status === "analysed" ? "teal" : "slate"}>
                    {result.explanation.status === "analysed"
                      ? "Analysed"
                      : result.explanation.status === "not_analysed_language"
                        ? "Not analysed (language)"
                        : "Not provided"}
                  </StatusBadge>
                </div>
                {result.explanation.text ? (
                  <p className="text-slate-100 leading-relaxed">
                    {renderHighlightedExplanation(
                      result.explanation.text,
                      result.explanation.highlights
                    )}
                  </p>
                ) : (
                  <p className="text-slate-400">
                    {result.explanation.status === "not_analysed_language"
                      ? "Your Devanagari explanation is kept in the editor box above. Automated analysis currently supports English only."
                      : "No written explanation was provided."}
                  </p>
                )}
              </div>

              {result.explanation.redactions.length > 0 ? (
                <p className="rounded-lg border border-teal-400/40 bg-teal-950/35 p-2 text-xs text-teal-100">
                  Personal details were replaced before analysis (
                  {result.explanation.redactions.join(", ")}).
                </p>
              ) : null}

              {result.notices.includes("reasoning_not_validated") ? (
                <p className="rounded-lg border border-amber-400/40 bg-amber-950/30 p-2.5 text-xs text-amber-100">
                  Answer correctness does not confirm your reasoning method. Review the expected
                  reasoning below to check your steps.
                </p>
              ) : null}

              {error ? (
                <p
                  role="alert"
                  className="rounded-lg border border-rose-400/40 bg-rose-950/40 p-2 text-xs text-rose-100"
                >
                  {error}
                </p>
              ) : null}

              <p className="text-xs text-slate-300">
                Correct answer:{" "}
                <span className="font-semibold text-white">{result.correct_answer_label}</span>
              </p>

              {result.findings.map((f, idx) => (
                <div
                  key={`${f.misconception_code}-${idx}`}
                  className="rounded-xl border border-violet-400/50 bg-violet-950/40 p-4 space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-semibold text-white">{f.name}</p>
                    <StatusBadge tone="amber">Draft rule</StatusBadge>
                  </div>
                  <p className="text-xs text-slate-200">{f.student_message}</p>
                  <p className="text-xs">
                    Evidence quote:{" "}
                    <mark className="rounded bg-amber-500/30 px-1.5 py-0.5 text-amber-100">
                      {f.quote}
                    </mark>
                  </p>
                  <p className="text-xs text-teal-200">
                    Suggested concept to review: <strong>{f.suspected_gap_code}</strong>
                  </p>
                </div>
              ))}

              {result.pattern_checks.map((pc, idx) => (
                <div
                  key={`${pc.misconception_id}-${idx}`}
                  className="rounded-xl border border-amber-400/40 bg-amber-950/30 p-3 text-xs space-y-1"
                >
                  <p className="font-semibold text-amber-100">Not confirmed yet — {pc.name}</p>
                  <p className="text-slate-200">{pc.message}</p>
                </div>
              ))}

              <div className="rounded-xl border border-slate-700 bg-slate-900/70 p-3.5 text-xs space-y-1">
                <p className="font-semibold text-slate-200">Prerequisite trace</p>
                <p className="text-slate-300">{result.trace.message}</p>
                {result.trace.steps.length > 0 ? (
                  <p className="text-teal-200">
                    {result.trace.steps.map((s) => `${s.concept_id}: ${s.name}`).join(" → ")}
                  </p>
                ) : null}
              </div>

              {result.solution_explanation || result.expected_reasoning ? (
                <div
                  aria-label="Suggested solution and expected reasoning"
                  className="rounded-xl border border-teal-500/35 bg-teal-950/25 p-3.5 text-xs space-y-1.5"
                >
                  <p className="font-semibold text-teal-200">
                    Suggested solution / Expected reasoning
                  </p>
                  {result.solution_explanation ? (
                    <p className="text-slate-100">{result.solution_explanation}</p>
                  ) : null}
                  {result.expected_reasoning ? (
                    <p className="text-slate-300">{result.expected_reasoning}</p>
                  ) : null}
                </div>
              ) : null}

              {result.badges_earned.length > 0 ? (
                <div className="rounded-xl border border-teal-400/50 bg-teal-950/40 p-3 text-xs text-teal-100">
                  Badge earned: {result.badges_earned.map((b) => b.title).join(", ")}
                </div>
              ) : null}

              {exercise ? (
                <div className="rounded-xl border border-blue-400/40 bg-slate-900/80 p-4 space-y-3">
                  <h3 className="text-sm font-bold text-white">Practice: {exercise.title}</h3>
                  <p className="text-xs text-slate-200">{exercise.prompt}</p>
                  <div className="space-y-2">
                    {exercise.options.map((o) => (
                      <label
                        key={o.id}
                        className="flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-slate-700 bg-slate-950 px-3 text-xs text-slate-200"
                      >
                        <input
                          type="radio"
                          name="cat-ex"
                          checked={exChoice === o.id}
                          onChange={() => setExChoice(o.id)}
                          className="accent-teal-400"
                        />
                        {o.label}
                      </label>
                    ))}
                  </div>
                  <button
                    type="button"
                    disabled={!exChoice}
                    onClick={() => void handleExerciseSubmit()}
                    className="min-h-9 rounded-lg bg-teal-600 px-3.5 text-xs font-semibold text-white disabled:bg-slate-700"
                  >
                    Check exercise
                  </button>
                  {exFeedback ? (
                    <p className="text-xs text-teal-100">
                      {exFeedback.correct
                        ? `Correct! ${exFeedback.explanation ?? ""}`
                        : exFeedback.hint
                          ? `Hint: ${exFeedback.hint}`
                          : exFeedback.explanation}
                    </p>
                  ) : null}
                </div>
              ) : null}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
