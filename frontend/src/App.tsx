import { Link, Route, Routes } from "react-router-dom";

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <nav
          aria-label="Primary"
          className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3"
        >
          <Link
            to="/"
            className="text-xl font-bold text-slate-900 no-underline min-h-11 inline-flex items-center"
          >
            RootTrace
          </Link>
          <div className="flex items-center gap-4 text-sm font-medium">
            <Link to="/questions" className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950">
              Questions
            </Link>
            <Link to="/about" className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950">
              About
            </Link>
            <Link to="/privacy" className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950">
              Privacy
            </Link>
          </div>
        </nav>
      </header>
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-8">{children}</main>
    </div>
  );
}

function LandingPage() {
  return (
    <section className="space-y-4">
      <span className="inline-block rounded bg-amber-100 px-2.5 py-1 text-sm font-medium text-amber-900">
        Demo data (synthetic)
      </span>
      <h1 className="text-3xl font-bold text-slate-900">
        Find the idea behind the answer.
      </h1>
      <p className="text-slate-700">
        RootTrace checks a fraction answer, identifies patterns in written reasoning
        and quotes the supporting words, and suggests an idea to practise from an
        authored, draft prerequisite map.
      </p>
      <p className="text-sm text-slate-600">
        RootTrace does not measure learning or claim accuracy.
      </p>
      <div>
        <Link
          to="/questions"
          className="inline-flex min-h-11 items-center rounded bg-blue-700 px-5 py-2.5 font-semibold text-white hover:bg-blue-800"
        >
          Go to questions
        </Link>
      </div>
    </section>
  );
}

function PlaceholderRoute({ title, detail }: { title: string; detail: string }) {
  return (
    <section className="space-y-3">
      <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
      <p className="text-slate-700">{detail}</p>
    </section>
  );
}

function NotFoundPage() {
  return (
    <section className="space-y-3">
      <h1 className="text-2xl font-bold text-slate-900">Page not found</h1>
      <p className="text-slate-700">The page you requested does not exist.</p>
      <Link to="/" className="text-blue-700 underline min-h-11 inline-flex items-center">
        Return home
      </Link>
    </section>
  );
}

export default function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route
          path="/questions"
          element={
            <PlaceholderRoute
              title="Questions"
              detail="Question list will be wired in M5–M8."
            />
          }
        />
        <Route
          path="/questions/:itemId"
          element={
            <PlaceholderRoute
              title="Question"
              detail="Question and diagnosis view will be wired in M5–M8."
            />
          }
        />
        <Route
          path="/about"
          element={
            <PlaceholderRoute
              title="About RootTrace"
              detail="RootTrace identifies patterns in written reasoning and quotes the supporting words. Accuracy has not been measured."
            />
          }
        />
        <Route
          path="/privacy"
          element={
            <PlaceholderRoute
              title="Privacy Notice"
              detail="Explanations exist only in memory during a request. No cookies, accounts, or saved history are used."
            />
          }
        />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Shell>
  );
}
