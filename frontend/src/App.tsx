import { Link, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { AuthProvider } from "./lib/auth";
import { I18nProvider } from "./lib/i18n";
import { AboutPage } from "./routes/AboutPage";
import { AuthPage } from "./routes/AuthPage";
import { ConceptMapPage } from "./routes/ConceptMapPage";
import { LandingPage } from "./routes/LandingPage";
import { PrivacyPage } from "./routes/PrivacyPage";
import { QuestionDetailPage } from "./routes/QuestionDetailPage";
import { QuestionsPage } from "./routes/QuestionsPage";
import { SettingsPage } from "./routes/SettingsPage";
import { CatalogQuestionPage } from "./routes/student/CatalogQuestionPage";
import { StudentDashboardPage } from "./routes/student/StudentDashboardPage";
import { TeacherDashboardPage } from "./routes/teacher/TeacherDashboardPage";
import { VisualLabPage } from "./routes/VisualLabPage";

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
    <I18nProvider>
      <AuthProvider>
        <AppShell>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/questions" element={<QuestionsPage />} />
            <Route path="/questions/:itemId" element={<QuestionDetailPage />} />
            <Route path="/solve/:code" element={<CatalogQuestionPage />} />
            <Route path="/visuals" element={<VisualLabPage />} />
            <Route path="/concepts" element={<ConceptMapPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route path="/student" element={<StudentDashboardPage />} />
            <Route path="/teacher" element={<TeacherDashboardPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AppShell>
      </AuthProvider>
    </I18nProvider>
  );
}
