type BadgeTone =
  | "amber"
  | "violet"
  | "emerald"
  | "green"
  | "teal"
  | "indigo"
  | "slate"
  | "rose"
  | "red";

const TONE_CLASSES: Record<BadgeTone, string> = {
  amber: "border-amber-400/40 bg-amber-950/70 text-amber-100",
  violet: "border-violet-400/40 bg-violet-950/70 text-violet-100",
  emerald: "border-emerald-400/40 bg-emerald-950/70 text-emerald-100",
  green: "border-emerald-400/40 bg-emerald-950/70 text-emerald-100",
  teal: "border-teal-400/40 bg-teal-950/70 text-teal-100",
  indigo: "border-indigo-400/40 bg-indigo-950/70 text-indigo-100",
  slate: "border-slate-500/40 bg-slate-800/80 text-slate-100",
  rose: "border-rose-400/40 bg-rose-950/70 text-rose-100",
  red: "border-rose-400/40 bg-rose-950/70 text-rose-100",
};

export function StatusBadge({
  children,
  tone = "slate",
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-medium ${TONE_CLASSES[tone]}`}
    >
      {children}
    </span>
  );
}
