import { lazy, Suspense, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { LoadingState } from "../components/FeedbackStates";
import { StatusBadge } from "../components/StatusBadge";

const FractionsVisualizer = lazy(() =>
  import("../visualizers/FractionsVisualizer").then((m) => ({ default: m.FractionsVisualizer }))
);
const DecimalsVisualizer = lazy(() =>
  import("../visualizers/DecimalsVisualizer").then((m) => ({ default: m.DecimalsVisualizer }))
);
const RatiosPercentagesVisualizer = lazy(() =>
  import("../visualizers/RatiosPercentagesVisualizer").then((m) => ({
    default: m.RatiosPercentagesVisualizer,
  }))
);
const IntegersVisualizer = lazy(() =>
  import("../visualizers/IntegersVisualizer").then((m) => ({ default: m.IntegersVisualizer }))
);
const AlgebraVisualizer = lazy(() =>
  import("../visualizers/AlgebraVisualizer").then((m) => ({ default: m.AlgebraVisualizer }))
);
const GeometryVisualizer = lazy(() =>
  import("../visualizers/GeometryVisualizer").then((m) => ({ default: m.GeometryVisualizer }))
);

type ModelKey = "fractions" | "decimals" | "ratios" | "integers" | "algebra" | "geometry";

const MODELS: { key: ModelKey; label: string; desc: string }[] = [
  { key: "fractions", label: "Fractions (3D)", desc: "3D pie slices, bars, and equivalent fraction comparison." },
  { key: "decimals", label: "Decimals (3D)", desc: "Tenths/hundredths blocks and decimal number line." },
  { key: "ratios", label: "Ratios & %", desc: "Proportional ratio bars and interactive 10×10 percentage grids." },
  { key: "integers", label: "Integers", desc: "Interactive number line jumps and distance from zero." },
  { key: "algebra", label: "Algebra", desc: "Equation balance scale and zero-pair algebra tiles." },
  { key: "geometry", label: "Geometry (3D)", desc: "Rotatable cube, cuboid, prism, and square pyramid with exact formulas." },
];

export function VisualLabPage() {
  const [params, setParams] = useSearchParams();
  const initial = (params.get("model") as ModelKey) || "fractions";
  const [active, setActive] = useState<ModelKey>(
    MODELS.some((m) => m.key === initial) ? initial : "fractions"
  );

  function selectModel(key: ModelKey) {
    setActive(key);
    setParams({ model: key });
  }

  const currentMeta = MODELS.find((m) => m.key === active) ?? MODELS[0];

  return (
    <div className="space-y-6">
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-white">Interactive Visual Math Lab</h1>
            <p className="text-sm text-slate-300">{currentMeta.desc}</p>
          </div>
          <StatusBadge tone="indigo">WebGL 3D + Accessible 2D Fallback</StatusBadge>
        </div>

        <div role="tablist" aria-label="Mathematics visual models" className="flex flex-wrap gap-2">
          {MODELS.map((m) => (
            <button
              key={m.key}
              type="button"
              role="tab"
              aria-selected={active === m.key}
              onClick={() => selectModel(m.key)}
              className={`min-h-11 rounded-xl border px-4 text-sm font-medium transition-colors ${
                active === m.key
                  ? "border-violet-400 bg-gradient-to-r from-violet-600/40 to-teal-600/25 text-white"
                  : "border-slate-700 bg-slate-900/70 text-slate-300 hover:border-violet-400/60 hover:text-white"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </section>

      <section className="rt-card rounded-2xl p-5 sm:p-6">
        <Suspense fallback={<LoadingState message="Loading interactive visual model..." />}>
          {active === "fractions" ? <FractionsVisualizer /> : null}
          {active === "decimals" ? <DecimalsVisualizer /> : null}
          {active === "ratios" ? <RatiosPercentagesVisualizer /> : null}
          {active === "integers" ? <IntegersVisualizer /> : null}
          {active === "algebra" ? <AlgebraVisualizer /> : null}
          {active === "geometry" ? <GeometryVisualizer /> : null}
        </Suspense>
      </section>
    </div>
  );
}
