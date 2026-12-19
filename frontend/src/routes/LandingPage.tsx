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
        </div>

        <div className="space-y-3 max-w-2xl">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
            Find the idea behind the answer.
          </h1>
          <p className="text-slate-200 leading-relaxed">
            RootTrace checks a fraction answer, identifies patterns in written English
            reasoning and quotes the supporting words, and suggests an idea to practise
            from an authored, draft prerequisite map.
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
            to="/about"
            className="inline-flex min-h-11 items-center rounded-xl border border-slate-600 bg-slate-900/80 px-4 py-2.5 text-sm font-medium text-slate-100 hover:border-violet-400 no-underline"
          >
            How claims &amp; limits work
          </Link>
        </div>
      </section>

      <section aria-label="How RootTrace works" className="space-y-3">
        <h2 className="text-xl font-bold text-white">How it works</h2>
        <StepStrip activeStep={1} />
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <div className="rt-card rounded-2xl p-5 space-y-2.5">
          <h2 className="text-lg font-semibold text-white">What RootTrace does</h2>
          <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-200">
            <li>Checks exact fraction answers deterministically.</li>
            <li>Quotes exact words from your English explanation when a pattern matches.</li>
            <li>Shows a prerequisite path only when human reviewers have approved it.</li>
            <li>Offers one practice exercise with a hint and explanation.</li>
          </ul>
        </div>

        <div className="rt-card rounded-2xl p-5 space-y-2.5">
          <h2 className="text-lg font-semibold text-white">What RootTrace does not do</h2>
          <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-200">
            <li>It does not know what a student understands or measure learning.</li>
            <li>It does not claim accuracy; accuracy has not been measured.</li>
            <li>It covers only six fraction demo questions in English.</li>
            <li>It stores nothing: no accounts, no cookies, and no saved history.</li>
          </ul>
        </div>
      </section>
    </div>
  );
}
