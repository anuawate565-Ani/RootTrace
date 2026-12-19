import { Link, Route, Routes } from "react-router-dom";
import { AboutPage } from "./routes/AboutPage";
import { LandingPage } from "./routes/LandingPage";
import { PrivacyPage } from "./routes/PrivacyPage";
import { QuestionDetailPage } from "./routes/QuestionDetailPage";
import { QuestionsPage } from "./routes/QuestionsPage";

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <nav
          aria-label="Primary"
          className="mx-auto flex w-full max-w-4xl items-center justify-between px-4 py-3"
        >
          <Link
            to="/"
            className="text-xl font-bold text-slate-900 no-underline min-h-11 inline-flex items-center"
          >
            RootTrace
          </Link>
          <div className="flex items-center gap-4 text-sm font-medium">
            <Link
              to="/questions"
              className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950"
            >
              Questions
            </Link>
            <Link
              to="/about"
              className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950"
            >
              About
            </Link>
            <Link
              to="/privacy"
              className="min-h-11 inline-flex items-center text-slate-700 hover:text-slate-950"
            >
              Privacy
            </Link>
          </div>
        </nav>
      </header>
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-8">{children}</main>
    </div>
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
        <Route path="/questions" element={<QuestionsPage />} />
        <Route path="/questions/:itemId" element={<QuestionDetailPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Shell>
  );
}
