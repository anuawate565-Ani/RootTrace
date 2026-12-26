import { useState } from "react";

const MIN = -10;
const MAX = 10;

export function IntegersVisualizer() {
  const [start, setStart] = useState(-3);
  const [delta, setDelta] = useState(5);

  const rawEnd = start + delta;
  const end = Math.max(MIN, Math.min(MAX, rawEnd));

  const toX = (n: number) => ((n - MIN) / (MAX - MIN)) * 660 + 20;
  const sx = toX(start);
  const ex = toX(end);
  const midX = (sx + ex) / 2;
  const arcHeight = Math.max(36, Math.abs(ex - sx) * 0.28);

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-violet-500/30 bg-slate-950/90 p-4 overflow-x-auto">
        <svg viewBox="0 0 700 175" className="w-full min-w-[540px]" role="img" aria-label={`Number line showing ${start} ${delta >= 0 ? "+" : "-"} ${Math.abs(delta)} = ${rawEnd}`}>
          {/* Jump arc */}
          {delta !== 0 ? (
            <path
              d={`M ${sx} 112 Q ${midX} ${112 - arcHeight} ${ex} 112`}
              fill="none"
              stroke={delta >= 0 ? "#2dd4bf" : "#f59e0b"}
              strokeWidth="4"
              strokeLinecap="round"
            />
          ) : null}
          <text
            x={midX}
            y={Math.max(20, 112 - arcHeight * 0.65)}
            fill={delta >= 0 ? "#5eead4" : "#fcd34d"}
            textAnchor="middle"
            fontSize="14"
            fontWeight="bold"
          >
            {delta >= 0 ? `Move +${delta} right` : `Move ${delta} left`}
          </text>

          {/* Axis */}
          <line x1="15" y1="112" x2="685" y2="112" stroke="#64748b" strokeWidth="3" />

          {Array.from({ length: MAX - MIN + 1 }, (_, idx) => {
            const val = MIN + idx;
            const x = toX(val);
            const isZero = val === 0;
            const isStart = val === start;
            const isEnd = val === end;
            return (
              <g key={val}>
                <line
                  x1={x}
                  y1={isZero ? 96 : 104}
                  x2={x}
                  y2={isZero ? 128 : 120}
                  stroke={isZero ? "#ffffff" : "#94a3b8"}
                  strokeWidth={isZero ? 2.5 : 1.5}
                />
                <text
                  x={x}
                  y={146}
                  textAnchor="middle"
                  fontSize="12"
                  fill={isZero ? "#ffffff" : "#cbd5e1"}
                  fontWeight={isZero ? "bold" : "normal"}
                >
                  {val}
                </text>
                {isStart ? <circle cx={x} cy={112} r="8" fill="#8b5cf6" stroke="#ffffff" strokeWidth="2" /> : null}
                {isEnd ? <circle cx={x} cy={112} r="8" fill="#14b8a6" stroke="#0f172a" strokeWidth="2" /> : null}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-violet-500/30 bg-slate-900/70 p-4 space-y-2">
          <label className="block text-sm font-medium text-violet-200">
            Starting integer: {start} (Distance from zero: |{start}| = {Math.abs(start)})
            <input
              type="range"
              min={-10}
              max={10}
              value={start}
              onChange={(e) => setStart(Number(e.target.value))}
              className="mt-2 w-full accent-violet-500"
            />
          </label>
        </div>
        <div className="rounded-xl border border-teal-500/30 bg-slate-900/70 p-4 space-y-2">
          <label className="block text-sm font-medium text-teal-200">
            Change (add/subtract): {delta >= 0 ? `+${delta}` : delta}
            <input
              type="range"
              min={-8}
              max={8}
              value={delta}
              onChange={(e) => setDelta(Number(e.target.value))}
              className="mt-2 w-full accent-teal-500"
            />
          </label>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-700 bg-slate-900/80 p-4 text-sm">
        <p className="font-bold text-white">
          {start} {delta >= 0 ? `+ ${delta}` : `- ${Math.abs(delta)}`} = {rawEnd}
          {rawEnd !== end ? " (extends past displayed range)" : ""}
        </p>
        <p className="text-xs text-slate-300">
          Distance of result from zero: |{rawEnd}| = {Math.abs(rawEnd)}.
        </p>
        <button
          type="button"
          onClick={() => {
            setStart(-3);
            setDelta(5);
          }}
          className="min-h-9 rounded-lg border border-slate-600 px-3 text-xs text-slate-100"
        >
          Reset (-3 + 5)
        </button>
      </div>
    </div>
  );
}
