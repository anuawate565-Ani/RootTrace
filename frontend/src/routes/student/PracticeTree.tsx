import { useRef, useState } from "react";
import type { StudentDashboardData } from "../../lib/platformApi";

const milestones = [0, 1, 3, 7, 14, 21, 30];
const names = ["Seed", "Sprout", "Seedling", "Small plant", "First flowers", "Young tree", "Blossoming tree"];

const stories = [
  "A little seed is waiting in the soil. Try a maths question to wake it up.",
  "Two leaves have popped up! Your first day of practice helped the seed sprout.",
  "A second pair of leaves unfolds as the stem grows taller.",
  "Three pairs of leaves now catch the sunlight.",
  "A pink flower opens above the leaves.",
  "A sturdy trunk and spreading branches hold up a leafy crown.",
  "Pink blossoms cover the branches. Every new practice day still counts!",
];

function Tree({ stage, size = "w-32 sm:w-40" }: { stage: number; size?: string }) {
  const tree = stage >= 5;
  const height = [0, 23, 38, 53, 64, 64, 69][stage];
  return (
    <svg aria-hidden="true" viewBox="0 0 160 130" className={`practice-tree shrink-0 ${size}`}>
      <circle cx="80" cy="65" r="61" fill="#2dd4bf" opacity=".08" />
      <circle cx="80" cy="65" r="50" fill="#2dd4bf" opacity=".07" />
      <ellipse cx="80" cy="109" rx="56" ry="10" fill="#080e20" />
      <path d="M28 108 Q80 83 132 108 Q80 122 28 108" fill="#537252" />
      <path d="M39 105 Q80 86 121 105 Q80 112 39 105" fill="#9dbb68" />
      {stage === 0 ? (
        <g transform="translate(80 87) rotate(38)">
          <path d="M0 -21 Q-16 -5 -13 7 C-10 24 15 20 14 3 Q12 -8 0 -21" fill="#c47b40" />
          <path d="M0 -21 Q-18 -1 -8 11 Q-3 17 4 13 Q-5 5 0 -21" fill="#fdd592" />
          <path d="M4 -8 Q10 0 8 6" fill="none" stroke="#ffe4ae" strokeWidth="2" strokeLinecap="round" />
        </g>
      ) : (
        <g transform="translate(80 102)">
          <path d={`M0 0 V-${height}`} stroke={tree ? "#d99e73" : "#5ad5a5"} strokeWidth={tree ? 9 : 4} strokeLinecap="round" />
          {tree ? (
            <>
              <path d="M0 -25 L-27 -49 M0 -35 L26 -58" stroke="#d99e73" strokeWidth="6" />
              {[[0,-59,32],[-29,-49,21],[26,-53,24],[-12,-70,20],[13,-70,17]].map(([x,y,r],i) =>
                <circle key={i} cx={x} cy={y} r={r} fill={["#047857","#0d9488","#10b981","#34d399","#6ee7b7"][i]} />
              )}
            </>
          ) : Array.from({ length: stage }, (_, i) => (
            <g key={i} transform={`translate(0 ${-height + i * 14}) scale(${0.65 + i * 0.12})`}>
              {[-1,1].map(side => (
                <path key={side} transform={`scale(${side} 1)`} d="M0 0 Q0 -20 35 -20 Q31 6 0 0" fill={side === 1 ? "#6ee7b7" : "#14b8a6"} />
              ))}
            </g>
          ))}
          {(stage === 4 || stage === 6) && (tree ? [[-33,-51],[14,-69],[31,-47],[-13,-75],[0,-46]] : [[0,-72]]).map(([x,y]) => (
            <g key={x} transform={`translate(${x} ${y}) scale(${tree ? 0.74 : 1.2})`}>
              {[0,72,144,216,288].map(a => <circle key={a} transform={`rotate(${a})`} cy="-6" r="5" fill="#f9a8d4" />)}
              <circle r="4" fill="#fde68a" />
            </g>
          ))}
        </g>
      )}
    </svg>
  );
}

export function PracticeTree({ growth, onPractice }: {
  growth: NonNullable<StudentDashboardData["growth"]>;
  onPractice: () => void;
}) {
  const { days, streak, best, today } = growth;
  const stage = milestones.filter(day => days >= day).length - 1;
  const next = milestones[stage + 1];
  const remaining = next ? next - days : 0;
  const dialog = useRef<HTMLDialogElement>(null);
  const [preview, setPreview] = useState(stage);
  return (
    <section aria-label="My maths tree" className="rt-card relative rounded-2xl flex flex-wrap items-center justify-center gap-4 p-4 sm:px-6">
      <Tree stage={stage} />
      <div className="flex-1 min-w-[min(100%,180px)] space-y-2">
        <h2 className="text-lg font-bold text-white">My maths tree · {names[stage]}</h2>
        <p className="text-sm text-teal-200">{days} practice {days === 1 ? "day" : "days"} · {next
          ? `${remaining} more ${remaining === 1 ? "day" : "days"} to reach “${names[stage + 1]}”`
          : "Your tree is in full bloom!"}</p>
        {next && <div role="progressbar" aria-label="Practice days towards next stage" aria-valuenow={days} aria-valuemax={next} className="max-w-md h-2 rounded-full overflow-hidden bg-slate-700">
          <div className="h-full rounded-full bg-gradient-to-r from-teal-500 to-emerald-300" style={{ width: `${100 * days / next}%` }} />
        </div>}
        <p className="text-sm text-slate-300">{today ? "✓ You practised today!" : "Try one question today. Mistakes count too!"}</p>
      </div>
      <div className="space-y-2 text-center">
        <p className="text-amber-300 font-bold">🔥 {streak}-day streak</p>
        <p className="text-xs text-slate-300">Best streak · {best} {best === 1 ? "day" : "days"}</p>
        <button type="button" aria-haspopup="dialog" className="cursor-pointer text-teal-200 font-semibold text-sm after:absolute after:inset-0 after:rounded-2xl hover:after:ring-1 hover:after:ring-teal-300 focus-visible:after:ring-2 focus-visible:after:ring-teal-300"
          onClick={() => { setPreview(stage); dialog.current?.showModal(); }}>
          Explore growth →
        </button>
        {!today && <button type="button" className="relative block mx-auto rt-btn-primary min-h-11 rounded-xl px-4 font-semibold" onClick={onPractice}>Try a question</button>}
      </div>
      <dialog ref={dialog} aria-labelledby="tree-title" className="fixed inset-0 m-auto w-[min(94vw,850px)] max-h-[90dvh] overflow-y-auto rounded-3xl border border-slate-700 bg-[#10182f] text-white shadow-2xl backdrop:bg-slate-950/80 backdrop:backdrop-blur-sm">
        <div className="p-4 sm:p-7 space-y-5">
          <div className="flex justify-between items-center gap-2">
            <div>
              <h2 id="tree-title" className="text-2xl font-bold">My maths tree</h2>
              <p className="text-sm text-slate-300">{days} practice {days === 1 ? "day" : "days"} · {streak}-day streak</p>
            </div>
            <button type="button" className="rounded-xl border border-slate-600 px-4 min-h-11 hover:bg-slate-700" onClick={() => dialog.current?.close()}>Close</button>
          </div>
          <div className="rounded-2xl bg-gradient-to-br from-teal-950 via-[#11233d] to-indigo-950 flex flex-col sm:flex-row items-center gap-3 px-5 py-4 sm:px-8">
            <Tree key={preview} stage={preview} size="w-44 sm:w-64" />
            <div aria-live="polite" className="space-y-2">
              <p className="text-teal-200 font-semibold text-sm">{preview === stage ? "Your tree now" : preview < stage ? "Already reached" : "Preview"} · Stage {preview + 1} of 7</p>
              <h3 className="text-3xl font-bold">{names[preview]}</h3>
              <p className="text-slate-200">{stories[preview]}</p>
              {preview > stage && <p className="text-amber-200">Reach this stage after {milestones[preview]} practice days.</p>}
            </div>
          </div>
          <div>
            <h3 className="mb-3 font-semibold">Choose a stage to explore</h3>
            <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-7 gap-2">
              {names.map((name, i) => (
                <button type="button" key={name} aria-label={name + " · Day " + milestones[i]} aria-pressed={preview === i} aria-current={stage === i ? "step" : undefined}
                  onClick={() => setPreview(i)}
                  className="flex flex-col items-center rounded-xl border border-slate-700 p-1 pb-3 text-xs hover:border-teal-300 aria-pressed:border-teal-300 aria-pressed:bg-teal-400/10">
                  <Tree stage={i} size="w-full max-w-20" />
                  <span className="font-semibold">{name}</span>
                  <span className="mt-auto pt-1 text-slate-300">{i === 0 ? "Start" : `Day ${milestones[i]}`}</span>
                  {stage === i && <span className="text-teal-200 font-bold">You are here</span>}
                </button>
              ))}
            </div>
          </div>
          <p className="text-sm text-slate-300">Try a question or exercise to earn one practice day. Mistakes count too. A break resets your streak, but your tree keeps growing from where you left off.</p>
        </div>
      </dialog>
    </section>
  );
}
