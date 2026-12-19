import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { QuestionCard } from "../components/QuestionCard";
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
      <div className="space-y-2">
        <h1 className="text-2xl font-bold text-slate-900">Fraction Questions</h1>
        <p className="text-slate-700">
          Choose one of the six fraction items to check an answer and optional explanation.
        </p>
      </div>

      <ErrorBanner message={error} />
      {loading ? <p className="text-slate-700">Loading questions...</p> : null}

      <div className="grid gap-4">
        {items.map((item) => (
          <QuestionCard key={item.id} item={item} />
        ))}
      </div>
    </section>
  );
}
