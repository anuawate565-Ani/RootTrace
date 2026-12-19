import { Link } from "react-router-dom";
import { DRAFT_BADGE_TEXT } from "../lib/copy";
import type { Item } from "../lib/types";
import { FractionVisual } from "./FractionVisual";

export function QuestionCard({ item }: { item: Item }) {
  return (
    <article className="rounded-lg border border-slate-300 bg-white p-5 shadow-xs space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-slate-600">{item.id}</span>
        {item.status === "draft" ? (
          <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900">
            {DRAFT_BADGE_TEXT}
          </span>
        ) : null}
      </div>
      <h2 className="text-xl font-semibold text-slate-900">{item.stem}</h2>
      {item.visual ? <FractionVisual visual={item.visual} /> : null}
      <div>
        <Link
          to={`/questions/${item.id}`}
          className="inline-flex min-h-11 items-center rounded bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800"
        >
          Open question
        </Link>
      </div>
    </article>
  );
}
