import type { StudentDashboardData } from "../../lib/platformApi";

const milestones = [0, 1, 3, 7, 14, 21, 30];
const names = ["Seed", "Sprout", "Seedling", "Small plant", "First flowers", "Young tree", "Blossoming tree"];

function Tree({ stage }: { stage: number }) {
  const tree = stage >= 5;
  const height = [0, 23, 38, 53, 64, 64, 69][stage];
  return (
    <svg aria-hidden="true" viewBox="0 0 160 130" className="practice-tree w-32 sm:w-40 shrink-0">
      <circle cx="80" cy="65" r="61" fill="#2dd4bf" opacity=".08" />
      <circle cx="80" cy="65" r="50" fill="#2dd4bf" opacity=".07" />
      <ellipse cx="80" cy="109" rx="56" ry="10" fill="#080e20" />
      <path d="M28 108 Q80 83 132 108 Q80 122 28 108" fill="#537252" />
      <path d="M39 105 Q80 86 121 105 Q80 112 39 105" fill="#9dbb68" />
      {stage === 0 ? (
        <ellipse cx="80" cy="95" rx="8" ry="12" transform="rotate(40 80 95)" fill="#fdba74" />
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
  return (
    <section aria-label="My maths tree" className="rt-card rounded-2xl flex flex-wrap items-center justify-center gap-4 p-4 sm:px-6">
      <Tree stage={stage} />
      <div className="flex-1 min-w-[min(100%,180px)] space-y-2">
        <h2 className="text-lg font-bold text-white">My maths tree · {names[stage]}</h2>
        <p className="text-sm text-teal-200">{days} practice {days === 1 ? "day" : "days"} · {next
          ? `${remaining} more ${remaining === 1 ? "day" : "days"} to reach “${names[stage + 1]}”`
          : "Your tree is in full bloom!"}</p>
        {next && <progress aria-label="Practice days towards next stage" className="block w-full max-w-md h-2 accent-teal-400" value={days} max={next} />}
        <p className="text-sm text-slate-300">{today ? "✓ You practised today!" : "Try one question today. Mistakes count too!"}</p>
      </div>
      <div className="space-y-2 text-center">
        <p className="text-amber-300 font-bold">🔥 {streak}-day streak</p>
        <p className="text-xs text-slate-300">Best streak · {best} {best === 1 ? "day" : "days"}</p>
        {!today && <button type="button" className="rt-btn-primary min-h-11 rounded-xl px-4 font-semibold" onClick={onPractice}>Try a question</button>}
      </div>
    </section>
  );
}
