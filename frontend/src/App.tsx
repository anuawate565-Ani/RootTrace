import { Link, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { AboutPage } from "./routes/AboutPage";
import { LandingPage } from "./routes/LandingPage";
import { PrivacyPage } from "./routes/PrivacyPage";
import { QuestionDetailPage } from "./routes/QuestionDetailPage";
import { QuestionsPage } from "./routes/QuestionsPage";

function NotFoundPage() {
  return (
    <section className="rt-card rounded-2xl p-6 space-y-3">
      <h1 className="text-2xl font-bold text-white">Page not found</h1>
      <p className="text-slate-300">The page you requested does not exist.</p>
      <Link
        to="/"
        className="inline-flex min-h-11 items-center text-violet-300 underline hover:text-white"
      >
        Return home
      </Link>
    </section>
  );
}

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/questions" element={<QuestionsPage />} />
        <Route path="/questions/:itemId" element={<QuestionDetailPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </AppShell>
  );
}
