const STEPS = [
  { num: 1, title: "Diagnose", subtitle: "Check your answer" },
  { num: 2, title: "Understand", subtitle: "See the reasoning" },
  { num: 3, title: "Trace", subtitle: "Related concepts" },
  { num: 4, title: "Practice", subtitle: "Build your skills" },
];

export function StepStrip({ activeStep }: { activeStep: 1 | 2 | 3 | 4 }) {
  return (
    <nav aria-label="Diagnosis progress" className="pt-2">
      <ol className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {STEPS.map((step) => {
          const isActive = step.num === activeStep;
          const isDone = step.num < activeStep;
          return (
            <li
              key={step.num}
              aria-current={isActive ? "step" : undefined}
              className={`flex items-center gap-3 rounded-xl border px-3.5 py-2.5 transition-colors ${
                isActive
                  ? "border-violet-400/70 bg-violet-950/50 text-white"
                  : isDone
                    ? "border-indigo-500/40 bg-slate-900/70 text-slate-100"
                    : "border-slate-800 bg-slate-950/60 text-slate-300"
              }`}
            >
              <span
                className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                  isActive
                    ? "bg-violet-500 text-white"
                    : isDone
                      ? "bg-indigo-600/80 text-white"
                      : "bg-slate-800 text-slate-200"
                }`}
              >
                {step.num}
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold leading-tight">{step.title}</p>
                <p className="text-xs text-slate-300 truncate">{step.subtitle}</p>
              </div>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
