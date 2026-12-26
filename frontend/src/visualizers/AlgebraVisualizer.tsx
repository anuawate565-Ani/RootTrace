import { useState } from "react";

export function AlgebraVisualizer() {
  const [tab, setTab] = useState<"tiles" | "balance">("balance");

  // Algebra tiles state
  const [posX, setPosX] = useState(2);
  const [negX, setNegX] = useState(0);
  const [posOne, setPosOne] = useState(3);
  const [negOne, setNegOne] = useState(0);

  // Equation balance scale: a*x + b = c (defaults to 2x + 3 = 11 -> x = 4)
  const [coeffA, setCoeffA] = useState(2);
  const [constB, setConstB] = useState(3);
  const [rhsC, setRhsC] = useState(11);
  const [stepMsg, setStepMsg] = useState("Start with the balanced equation.");

  const netX = posX - negX;
  const netOne = posOne - negOne;
  const expression = `${netX === 0 ? "" : netX === 1 ? "x" : netX === -1 ? "-x" : `${netX}x`}${netX !== 0 && netOne !== 0 ? (netOne > 0 ? " + " : " - ") : netOne < 0 ? "-" : ""}${netOne === 0 && netX !== 0 ? "" : Math.abs(netOne)}`;

  const currentTilt = coeffA > 0 && constB === 0 && rhsC % coeffA === 0 ? 0 : 0;

  function subtractConst() {
    if (constB === 0) return;
    const removed = constB;
    setConstB(0);
    setRhsC((prev) => prev - removed);
    setStepMsg(
      removed > 0
        ? `Subtracted ${removed} from both sides to isolate ${coeffA}x.`
        : `Added ${Math.abs(removed)} to both sides to isolate ${coeffA}x.`
    );
  }

  function divideCoeff() {
    if (coeffA <= 1) return;
    const div = coeffA;
    setCoeffA(1);
    setRhsC((prev) => Number((prev / div).toFixed(2)));
    setStepMsg(`Divided both sides by ${div} to find x.`);
  }

  function resetBalance() {
    setCoeffA(2);
    setConstB(3);
    setRhsC(11);
    setStepMsg("Balanced equation reset to 2x + 3 = 11.");
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setTab("balance")}
          className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${tab === "balance" ? "border-violet-400 bg-violet-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
        >
          Equation Balance Scale
        </button>
        <button
          type="button"
          onClick={() => setTab("tiles")}
          className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${tab === "tiles" ? "border-teal-400 bg-teal-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
        >
          Algebra Tiles
        </button>
      </div>

      {tab === "balance" ? (
        <div className="rounded-xl border border-violet-500/30 bg-slate-900/75 p-5 space-y-5">
          <div className="text-center space-y-1">
            <p className="text-2xl font-bold text-white">
              {coeffA === 1 ? "x" : `${coeffA}x`}
              {constB === 0 ? "" : constB > 0 ? ` + ${constB}` : ` - ${Math.abs(constB)}`} = {rhsC}
            </p>
            <p className="text-xs text-teal-200">{stepMsg}</p>
          </div>

          <div className="mx-auto max-w-xl py-4">
            <div
              className="relative flex items-end justify-between border-b-4 border-violet-400 pb-2 transition-transform"
              style={{ transform: `rotate(${currentTilt}deg)` }}
            >
              <div className="flex flex-wrap justify-center gap-1.5 rounded-t-xl border border-violet-400/40 bg-violet-950/60 p-3 min-w-[40%]">
                {Array.from({ length: Math.min(coeffA, 8) }, (_, i) => (
                  <span
                    key={`x-${i}`}
                    className="rounded-lg bg-violet-500 px-2.5 py-1.5 text-xs font-bold text-white"
                  >
                    x
                  </span>
                ))}
                {constB !== 0 ? (
                  <span className="rounded-lg bg-blue-500/90 px-2.5 py-1.5 text-xs font-bold text-white">
                    {constB > 0 ? `+${constB}` : constB}
                  </span>
                ) : null}
              </div>
              <div className="flex items-center justify-center rounded-t-xl border border-teal-400/40 bg-teal-950/60 p-3 min-w-[35%]">
                <span className="rounded-lg bg-teal-500 px-3 py-1.5 text-sm font-bold text-slate-950">
                  {rhsC}
                </span>
              </div>
            </div>
            <div className="mx-auto h-0 w-0 border-x-[22px] border-b-[28px] border-x-transparent border-b-slate-600" />
          </div>

          <div className="flex flex-wrap justify-center gap-2.5">
            <button
              type="button"
              disabled={constB === 0}
              onClick={subtractConst}
              className="min-h-10 rounded-xl bg-violet-600 px-4 text-sm font-semibold text-white disabled:bg-slate-700"
            >
              {constB >= 0 ? `Subtract ${constB} from both sides` : `Add ${Math.abs(constB)} to both sides`}
            </button>
            <button
              type="button"
              disabled={constB !== 0 || coeffA <= 1}
              onClick={divideCoeff}
              className="min-h-10 rounded-xl bg-teal-600 px-4 text-sm font-semibold text-white disabled:bg-slate-700"
            >
              Divide both sides by {coeffA}
            </button>
            <button
              type="button"
              onClick={resetBalance}
              className="min-h-10 rounded-xl border border-slate-600 px-4 text-sm text-slate-100"
            >
              Reset (2x + 3 = 11)
            </button>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-teal-500/30 bg-slate-900/75 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-lg font-bold text-white">Simplified Expression: {expression}</p>
            <button
              type="button"
              onClick={() => {
                const zx = Math.min(posX, negX);
                const z1 = Math.min(posOne, negOne);
                setPosX(posX - zx);
                setNegX(negX - zx);
                setPosOne(posOne - z1);
                setNegOne(negOne - z1);
              }}
              className="min-h-9 rounded-lg border border-teal-400/50 bg-teal-950/60 px-3 text-xs text-teal-100"
            >
              Cancel zero pairs (+1/-1, +x/-x)
            </button>
          </div>

          <div className="flex flex-wrap gap-2 min-h-20 rounded-xl border border-slate-700 bg-slate-950/80 p-3">
            {Array.from({ length: posX }, (_, i) => (
              <div key={`px-${i}`} className="flex h-12 w-24 items-center justify-center rounded-lg bg-violet-600 text-sm font-bold text-white">
                +x
              </div>
            ))}
            {Array.from({ length: negX }, (_, i) => (
              <div key={`nx-${i}`} className="flex h-12 w-24 items-center justify-center rounded-lg border border-rose-400 bg-rose-900/60 text-sm font-bold text-rose-100">
                -x
              </div>
            ))}
            {Array.from({ length: posOne }, (_, i) => (
              <div key={`p1-${i}`} className="flex h-12 w-12 items-center justify-center rounded-lg bg-teal-600 text-sm font-bold text-white">
                +1
              </div>
            ))}
            {Array.from({ length: negOne }, (_, i) => (
              <div key={`n1-${i}`} className="flex h-12 w-12 items-center justify-center rounded-lg border border-amber-400 bg-amber-900/60 text-sm font-bold text-amber-100">
                -1
              </div>
            ))}
          </div>

          <div className="grid gap-2 sm:grid-cols-4 text-xs">
            <button type="button" onClick={() => setPosX((v) => Math.min(8, v + 1))} className="min-h-10 rounded-lg border border-violet-400/40 bg-violet-950/50 text-violet-100">
              + Add x tile
            </button>
            <button type="button" onClick={() => setNegX((v) => Math.min(8, v + 1))} className="min-h-10 rounded-lg border border-rose-400/40 bg-rose-950/50 text-rose-100">
              + Add -x tile
            </button>
            <button type="button" onClick={() => setPosOne((v) => Math.min(10, v + 1))} className="min-h-10 rounded-lg border border-teal-400/40 bg-teal-950/50 text-teal-100">
              + Add 1 tile
            </button>
            <button type="button" onClick={() => setNegOne((v) => Math.min(10, v + 1))} className="min-h-10 rounded-lg border border-amber-400/40 bg-amber-950/50 text-amber-100">
              + Add -1 tile
            </button>
          </div>
          <p className="text-xs text-slate-300">
            Only matching tile shapes can be combined (for example, 2x + 3x = 5x, never 5x²).
          </p>
        </div>
      )}
    </div>
  );
}
