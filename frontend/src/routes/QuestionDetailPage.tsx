import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorBanner } from "../components/ErrorBanner";
import { ExplanationBox } from "../components/ExplanationBox";
import { FractionVisual } from "../components/FractionVisual";
import { OptionGroup } from "../components/OptionGroup";
import { ResultPanel } from "../components/ResultPanel";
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

  const [loadingPage, setLoadingPage] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Clear typed text and results on navigation (stateless client rule)
  useEffect(() => {
    let active = true;
    setSelectedOptionId("");
    setExplanation("");
    setResult(null);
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

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!item || !selectedOptionId || submitting) return;
    setSubmitting(true);
    setError(null);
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

  if (loadingPage) return <p className="text-slate-700">Loading question...</p>;
  if (!item) {
    return (
      <section className="space-y-3">
        <h1 className="text-2xl font-bold text-slate-900">Question not found</h1>
        <Link to="/questions" className="text-blue-700 underline min-h-11 inline-flex items-center">
          Back to questions
        </Link>
      </section>
    );
  }

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link to="/questions" className="text-sm font-medium text-blue-700 underline min-h-11 inline-flex items-center">
          ← All questions
        </Link>
        {item.status === "draft" ? (
          <span className="rounded bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-900">
            {DRAFT_BADGE_TEXT}
          </span>
        ) : null}
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-6 rounded-lg border border-slate-300 bg-white p-6"
      >
        <div className="space-y-3">
          <p className="text-sm font-semibold text-slate-600">{item.id}</p>
          <h1 className="text-2xl font-bold text-slate-900">{item.stem}</h1>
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
            className="min-h-11 rounded bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400"
          >
            {submitting ? "Checking..." : "Check my answer"}
          </button>

          {demoCases.length > 0 ? (
            <button
              type="button"
              onClick={handleLoadDemo}
              disabled={submitting}
              className="min-h-11 rounded border-2 border-slate-400 bg-white px-4 py-2 font-medium text-slate-900 hover:bg-slate-100"
            >
              Load a synthetic example
            </button>
          ) : null}
        </div>
      </form>

      <ErrorBanner message={error} />

      {result ? <ResultPanel result={result} options={item.options} /> : null}
    </section>
  );
}
