import { Link } from "react-router-dom";
import { RootTraceMark, SparklesIcon } from "../components/Icons";
import { StatusBadge } from "../components/StatusBadge";
import { StepStrip } from "../components/StepStrip";

export function LandingPage() {
  return (
    <div className="space-y-8">
      <section className="rt-card rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center gap-3">
          <RootTraceMark className="h-11 w-11" />
          <StatusBadge tone="amber">Demo data (synthetic)</StatusBadge>
          <StatusBadge tone="teal">Classes 5–8 · 26 Topics · 3D Visual Lab</StatusBadge>
        </div>

        <div className="space-y-3 max-w-2xl">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
            Find the idea behind the answer.
          </h1>
          <p className="text-slate-200 leading-relaxed">
            RootTrace checks mathematics answers deterministically, looks for exact evidence in
            written English reasoning, teaches concepts through interactive 3D and 2D models,
            recommends targeted practice, and gives teachers class-level insights separated by
            evidence strength.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <Link
            to="/questions"
            className="rt-btn-primary inline-flex min-h-11 items-center gap-2 rounded-xl px-5 py-2.5 font-semibold no-underline"
          >
            <SparklesIcon className="h-4 w-4" />
            <span>View the 6 questions</span>
          </Link>
          <Link
            to="/visuals"
            className="inline-flex min-h-11 items-center rounded-xl border border-teal-400/50 bg-teal-950/50 px-4 py-2.5 text-sm font-medium text-teal-100 hover:border-teal-300 no-underline"
          >
            Open 3D Visual Lab
          </Link>
          <Link
            to="/student"
            className="inline-flex min-h-11 items-center rounded-xl border border-violet-400/50 bg-violet-950/50 px-4 py-2.5 text-sm font-medium text-violet-100 hover:border-violet-300 no-underline"
          >
            Student Hub
          </Link>
          <Link
            to="/teacher"
            className="inline-flex min-h-11 items-center rounded-xl border border-slate-600 bg-slate-900/80 px-4 py-2.5 text-sm font-medium text-slate-100 hover:border-violet-400 no-underline"
          >
            Teacher Hub
          </Link>
        </div>
      </section>

      <section aria-label="Platform pillars" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[
          { title: "Diagnose", desc: "Exact substring evidence and negation-aware rules across Classes 5–8.", to: "/questions" },
          { title: "Visualize (3D + 2D)", desc: "Interactive Three.js fractions, decimals, geometry, plus ratios, integers, and algebra.", to: "/visuals" },
          { title: "Concept Map", desc: "Explore prerequisite links with strict draft vs approved educator review.", to: "/concepts" },
          { title: "Student Dashboard", desc: "Continue learning, Mistake Journal, progress bars, daily/weekly goals, and badges.", to: "/student" },
          { title: "Teacher Insights", desc: "Class rosters, assignments, tentative vs evidence-supported patterns, and CSV reports.", to: "/teacher" },
          { title: "Privacy & Safety", desc: "PII redaction, safety stop screen, rules-first engine, and Gemini disabled by default.", to: "/privacy" },
        ].map((p) => (
          <Link
            key={p.title}
            to={p.to}
            className="rt-card rounded-2xl p-5 space-y-1.5 no-underline hover:border-teal-400/60 transition-colors"
          >
            <h2 className="text-base font-bold text-white">{p.title}</h2>
            <p className="text-xs text-slate-300">{p.desc}</p>
          </Link>
        ))}
      </section>

      <section aria-label="How RootTrace works" className="space-y-3">
        <h2 className="text-xl font-bold text-white">How it works</h2>
        <StepStrip activeStep={1} />
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <div className="rt-card rounded-2xl p-5 space-y-2.5">
          <h2 className="text-lg font-semibold text-white">What RootTrace does</h2>
          <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-200">
            <li>Checks exact fraction and maths answers deterministically.</li>
            <li>Quotes exact words from your English explanation when a pattern matches.</li>
            <li>Shows a prerequisite path only when two human reviewers have approved it.</li>
            <li>Links every finding to an authored practice exercise and visual model.</li>
          </ul>
        </div>

        <div className="rt-card rounded-2xl p-5 space-y-2.5">
          <h2 className="text-lg font-semibold text-white">What RootTrace does not do</h2>
          <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-200">
            <li>It does not quantify understanding or claim unverified classroom outcomes.</li>
            <li>It does not claim accuracy; accuracy has not been measured.</li>
            <li>All new curriculum content and edges remain draft until human educator review.</li>
            <li>Anonymous MVP routes store nothing; accounts store data only when signed in.</li>
          </ul>
        </div>
      </section>
    </div>
  );
}
