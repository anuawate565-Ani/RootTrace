import { Link } from "react-router-dom";
import { DRAFT_BADGE_TEXT } from "../lib/copy";
import type { Item } from "../lib/types";
import { FractionText } from "./FractionText";
import { FractionVisual } from "./FractionVisual";
import { StatusBadge } from "./StatusBadge";

const ITEM_TOPICS: Record<string, string> = {
  D01: "F5 · Comparing unit fractions",
  D02: "F5 · Comparing unlike fractions",
  D03: "F2 · Numerator & denominator",
  D04: "F6 · Adding unlike fractions",
  D05: "F1 · Equal parts of a whole",
  D06: "F4 · Equivalent fractions",
};

export function QuestionCard({ item }: { item: Item }) {
  return (
    <article className="rt-card flex flex-col justify-between rounded-2xl p-5 space-y-4">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone="violet">Question {item.id}</StatusBadge>
            {ITEM_TOPICS[item.id] ? (
              <span className="text-xs font-medium text-slate-300">{ITEM_TOPICS[item.id]}</span>
            ) : null}
          </div>
          {item.status === "draft" ? (
            <StatusBadge tone="amber">{DRAFT_BADGE_TEXT}</StatusBadge>
          ) : null}
        </div>
        <h2 className="text-lg font-semibold text-white leading-snug">
          <FractionText text={item.stem} />
        </h2>
        {item.visual ? <FractionVisual visual={item.visual} /> : null}
      </div>

      <div className="pt-1">
        <Link
          to={`/questions/${item.id}`}
          className="rt-btn-primary inline-flex min-h-11 items-center rounded-xl px-4 py-2 text-sm font-semibold no-underline"
        >
          Open question →
        </Link>
      </div>
    </article>
  );
}
