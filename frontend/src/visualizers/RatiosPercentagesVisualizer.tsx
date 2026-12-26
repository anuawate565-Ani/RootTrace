import { useState } from "react";

export function RatiosPercentagesVisualizer() {
  const [partA, setPartA] = useState(3);
  const [partB, setPartB] = useState(5);
  const [scale, setScale] = useState(1);
  const [percent, setPercent] = useState(40);
  const [comparePercent, setComparePercent] = useState(60);

  const scaledA = partA * scale;
  const scaledB = partB * scale;
  const total = scaledA + scaledB;

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-violet-500/30 bg-slate-900/75 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-lg font-semibold text-white">Interactive Ratio Bars</h3>
          <span className="rounded-full border border-violet-400/40 bg-violet-950/70 px-3 py-1 text-xs font-semibold text-violet-100">
            Ratio {partA}:{partB} = {scaledA}:{scaledB} (Total: {total})
          </span>
        </div>

        <div className="flex h-12 w-full overflow-hidden rounded-xl border border-slate-700">
          <div
            className="flex items-center justify-center bg-violet-600 text-sm font-bold text-white transition-all"
            style={{ width: `${(scaledA / total) * 100}%` }}
          >
            {scaledA}
          </div>
          <div
            className="flex items-center justify-center bg-teal-600 text-sm font-bold text-white transition-all"
            style={{ width: `${(scaledB / total) * 100}%` }}
          >
            {scaledB}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3 text-xs text-slate-300">
          <label className="space-y-1">
            Part A: {partA}
            <input
              type="range"
              min={1}
              max={8}
              value={partA}
              onChange={(e) => setPartA(Number(e.target.value))}
              className="w-full accent-violet-500"
            />
          </label>
          <label className="space-y-1">
            Part B: {partB}
            <input
              type="range"
              min={1}
              max={8}
              value={partB}
              onChange={(e) => setPartB(Number(e.target.value))}
              className="w-full accent-teal-500"
            />
          </label>
          <label className="space-y-1">
            Scale factor (×): {scale}
            <input
              type="range"
              min={1}
              max={6}
              value={scale}
              onChange={(e) => setScale(Number(e.target.value))}
              className="w-full accent-blue-500"
            />
          </label>
        </div>
        <p className="text-xs text-slate-300">
          Multiplying both parts by {scale} keeps the proportion equal ({scaledA}:{scaledB}). Adding a constant does not preserve the ratio.
        </p>
      </div>

      <div className="rounded-xl border border-teal-500/30 bg-slate-900/75 p-5 space-y-4">
        <h3 className="text-lg font-semibold text-white">Percentage 10×10 Comparison Grid</h3>
        <div className="grid gap-6 md:grid-cols-2">
          {[
            { label: "Percent A", value: percent, set: setPercent, cls: "bg-violet-500" },
            { label: "Percent B", value: comparePercent, set: setComparePercent, cls: "bg-teal-500" },
          ].map((item) => (
            <div key={item.label} className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="font-semibold text-white">{item.label}</span>
                <span className="text-slate-300">
                  {item.value}% = {item.value}/100 = {(item.value / 100).toFixed(2)}
                </span>
              </div>
              <div
                className="grid grid-cols-10 gap-0.5 rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                role="group"
                aria-label={`${item.label} showing ${item.value} of 100 squares shaded`}
              >
                {Array.from({ length: 100 }, (_, i) => (
                  <button
                    key={i}
                    type="button"
                    aria-label={`Set ${item.label} to ${i + 1}%`}
                    onClick={() => item.set(i + 1)}
                    className={`h-4 rounded-[2px] transition-colors ${i < item.value ? item.cls : "bg-slate-800 hover:bg-slate-700"}`}
                  />
                ))}
              </div>
              <input
                type="range"
                min={0}
                max={100}
                value={item.value}
                onChange={(e) => item.set(Number(e.target.value))}
                className="w-full accent-teal-500"
                aria-label={`${item.label} slider`}
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
