import { Link } from "react-router-dom";

export function LandingPage() {
  return (
    <section className="space-y-6">
      <div className="space-y-3">
        <span className="inline-block rounded bg-amber-100 px-2.5 py-1 text-sm font-medium text-amber-900">
          Demo data (synthetic)
        </span>
        <h1 className="text-3xl font-bold text-slate-900">
          Find the idea behind the answer.
        </h1>
        <p className="text-slate-800">
          RootTrace checks a fraction answer, identifies patterns in written reasoning
          and quotes the supporting words, and suggests an idea to practise from an
          authored, draft prerequisite map.
        </p>
      </div>

      <div className="rounded-lg border border-slate-300 bg-white p-5 space-y-2">
        <h2 className="text-lg font-semibold text-slate-900">What RootTrace does not do</h2>
        <ul className="list-disc pl-5 space-y-1 text-sm text-slate-800">
          <li>It does not know what a student understands or measure learning.</li>
          <li>It does not claim accuracy; accuracy has not been measured.</li>
          <li>It covers only six fraction demo questions in English.</li>
          <li>It stores nothing: no accounts, no cookies, and no saved history.</li>
        </ul>
      </div>

      <div>
        <Link
          to="/questions"
          className="inline-flex min-h-11 items-center rounded bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800"
        >
          View the 6 questions
        </Link>
      </div>
    </section>
  );
}
