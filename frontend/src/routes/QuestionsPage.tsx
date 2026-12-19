import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState, LoadingState } from "../components/FeedbackStates";
import { QuestionCard } from "../components/QuestionCard";
import { StatusBadge } from "../components/StatusBadge";
import { fetchItems, mapErrorMessage } from "../lib/api";
import type { Item } from "../lib/types";

export function QuestionsPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchItems()
      .then((data) => {
        if (active) setItems(data);
      })
      .catch((err: unknown) => {
        if (active) setError(mapErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Fraction Questions</h1>
          <p className="text-sm text-slate-300">
            Choose one of the six fraction items to check an answer and optional explanation.
          </p>
        </div>
        <StatusBadge tone="amber">Demo data (synthetic)</StatusBadge>
      </div>

      <ErrorBanner message={error} />
      {loading ? <LoadingState message="Loading questions..." /> : null}

      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No questions available"
          description="No fraction items were returned by the server."
        />
      ) : null}

      <div className="grid gap-4 md:grid-cols-2">
        {items.map((item) => (
          <QuestionCard key={item.id} item={item} />
        ))}
      </div>
    </section>
  );
}
