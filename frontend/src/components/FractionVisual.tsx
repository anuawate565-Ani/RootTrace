import type { VisualSpec } from "../lib/types";

export function formatVisualLabel(visual: VisualSpec): string {
  const equality = visual.equal_parts ? "equal" : "unequal";
  return `Bar split into ${visual.parts} ${equality} parts, ${visual.shaded} shaded.`;
}

export function FractionVisual({ visual }: { visual: VisualSpec }) {
  const parts = Array.from({ length: visual.parts }, (_, idx) => {
    const isShaded = idx < visual.shaded;
    const widthPct =
      visual.widths && visual.widths.length === visual.parts
        ? visual.widths[idx] * 100
        : 100 / visual.parts;
    return { idx, isShaded, widthPct };
  });

  return (
    <div
      role="img"
      aria-label={formatVisualLabel(visual)}
      className="flex h-11 w-full max-w-xs overflow-hidden rounded-lg border-2 border-slate-300 bg-slate-950"
    >
      {parts.map((part) => (
        <div
          key={part.idx}
          style={{
            width: `${part.widthPct}%`,
            backgroundImage: part.isShaded
              ? "repeating-linear-gradient(45deg, #7c3aed, #7c3aed 6px, #4f46e5 6px, #4f46e5 12px)"
              : undefined,
          }}
          className={`h-full border-r border-slate-300 last:border-r-0 ${
            part.isShaded ? "bg-violet-700" : "bg-slate-900"
          }`}
        />
      ))}
    </div>
  );
}
