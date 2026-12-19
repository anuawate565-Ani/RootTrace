import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorBanner } from "../components/ErrorBanner";
import { ExplanationBox } from "../components/ExplanationBox";
import { EmptyState, LoadingState } from "../components/FeedbackStates";
import { FractionText } from "../components/FractionText";
import { FractionVisual } from "../components/FractionVisual";
import { SparklesIcon } from "../components/Icons";
import { OptionGroup } from "../components/OptionGroup";
import { ResultPanel } from "../components/ResultPanel";
import { StatusBadge } from "../components/StatusBadge";
import { StepStrip } from "../components/StepStrip";
import { fetchDemoCases, fetchItems, mapErrorMessage, submitDiagnosis } from "../lib/api";
import { DRAFT_BADGE_TEXT } from "../lib/copy";
import type { DemoCase, DiagnosisResponse, Item } from "../lib/types";

export function QuestionDetailPage() {
  const { itemId } = useParams<{ itemId: string }>();
  const [item, setItem] = useState<Item | null>(null);
  const [demoCases, setDemoCases] = useState<DemoCase[]>([]);
  const [selectedDemoIdx, setSelectedDemoIdx] = useState(0);

  const [selectedOptionId, setSelectedOptionId] = useState("");
  const [explanation, setExplanation] = useState("");
  const [result, setResult] = useState<DiagnosisResponse | null>(null);
  const [hasPractised, setHasPractised] = useState(false);

  const [loadingPage, setLoadingPage] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Clear typed text and results on navigation (stateless client rule)
  useEffect(() => {
    let active = true;
    setSelectedOptionId("");
    setExplanation("");
    setResult(null);
    setHasPractised(false);
    setError(null);
    setSelectedDemoIdx(0);
    setLoadingPage(true);

    Promise.all([fetchItems(), fetchDemoCases()])
      .then(([items, demos]) => {
        if (!active) return;
        const found = items.find((i) => i.id === itemId) ?? null;
        setItem(found);
        setDemoCases(demos.filter((d) => d.item_id === itemId));
      })
      .catch((err: unknown) => {
        if (active) setError(mapErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoadingPage(false);
      });

    return () => {
      active = false;
    };
  }, [itemId]);

  function handleLoadDemo() {
    if (demoCases.length === 0) return;
    const dc = demoCases[selectedDemoIdx % demoCases.length];
    setSelectedOptionId(dc.option_id);
    setExplanation(dc.explanation ?? "");
    setResult(null);
    setSelectedDemoIdx((prev) => (prev + 1) % demoCases.length);
  }

  function handleReset() {
    setSelectedOptionId("");
    setExplanation("");
    setResult(null);
    setHasPractised(false);
    setError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!item || !selectedOptionId || submitting) return;
    setSubmitting(true);
    setError(null);
    setHasPractised(false);
    try {
      const response = await submitDiagnosis({
        item_id: item.id,
        option_id: selectedOptionId,
        explanation: explanation.trim() ? explanation : null,
      });
      setResult(response);
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  if (loadingPage) return <LoadingState message="Loading question..." />;
  if (!item) {
    return (
      <EmptyState
        title="Question not found"
        description="The requested question ID does not exist in this demo set."
        action={
          <Link
            to="/questions"
            className="inline-flex min-h-11 items-center rounded-xl border border-slate-600 px-4 py-2 text-sm font-medium text-white hover:border-violet-400"
          >
            Back to questions
          </Link>
        }
      />
    );
  }

  const activeStep: 1 | 2 | 3 | 4 = !result
    ? 1
    : result.findings.length === 0
      ? 2
      : hasPractised
        ? 4
        : 3;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          to="/questions"
          className="inline-flex min-h-11 items-center text-sm font-medium text-violet-300 hover:text-white no-underline"
        >
          ← All questions
        </Link>
        {item.status === "draft" ? (
          <StatusBadge tone="amber">{DRAFT_BADGE_TEXT}</StatusBadge>
        ) : null}
      </div>

      <div className="grid gap-6 lg:grid-cols-12 lg:items-start">
        <form
          onSubmit={handleSubmit}
          className="rt-card lg:col-span-6 space-y-6 rounded-2xl p-5 sm:p-6"
        >
          <div className="space-y-3">
            <StatusBadge tone="violet">Question {item.id}</StatusBadge>
            <h1 className="text-2xl font-bold text-white leading-snug">
              <FractionText text={item.stem} />
            </h1>
            {item.visual ? <FractionVisual visual={item.visual} /> : null}
          </div>

          <OptionGroup
            name={`item-${item.id}`}
            legend="Choose your answer"
            options={item.options}
            selectedId={selectedOptionId}
            onChange={setSelectedOptionId}
            disabled={submitting}
          />

          <ExplanationBox value={explanation} onChange={setExplanation} disabled={submitting} />

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="submit"
              disabled={!selectedOptionId || submitting}
              className="rt-btn-primary inline-flex min-h-11 items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold disabled:cursor-not-allowed"
            >
              <SparklesIcon className="h-4 w-4" />
              <span>{submitting ? "Checking..." : "Check my answer"}</span>
            </button>

            {demoCases.length > 0 ? (
              <button
                type="button"
                onClick={handleLoadDemo}
                disabled={submitting}
                className="min-h-11 rounded-xl border border-slate-600 bg-slate-900/80 px-4 py-2 text-sm font-medium text-slate-100 hover:border-violet-400"
              >
                Load a synthetic example
              </button>
            ) : null}

            {selectedOptionId || explanation || result ? (
              <button
                type="button"
                onClick={handleReset}
                disabled={submitting}
                className="min-h-11 rounded-xl border border-slate-700 bg-transparent px-3.5 py-2 text-sm font-medium text-slate-300 hover:border-slate-500 hover:text-white"
              >
                Clear
              </button>
            ) : null}
          </div>
        </form>

        <div className="lg:col-span-6 space-y-4">
          <ErrorBanner message={error} />

          {result ? (
            <ResultPanel
              result={result}
              options={item.options}
              onExerciseAttempt={() => setHasPractised(true)}
            />
          ) : (
            <div className="rt-card rounded-2xl p-6 space-y-3 text-slate-200">
              <h2 className="text-lg font-semibold text-white">Results appear here</h2>
              <p className="text-sm text-slate-300 leading-relaxed">
                Choose an option and optionally explain your thinking in English, then select{" "}
                <strong className="text-white">Check my answer</strong>. RootTrace checks your
                answer first and only flags a reasoning pattern when your explanation supports it.
              </p>
            </div>
          )}
        </div>
      </div>

      <StepStrip activeStep={activeStep} />
    </div>
  );
}
