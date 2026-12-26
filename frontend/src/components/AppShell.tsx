import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { useI18n, type AppLanguage } from "../lib/i18n";
import { HomeIcon, InfoIcon, LayersIcon, RootTraceMark, ShieldIcon, SparklesIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { user, logout } = useAuth();
  const { language, setLanguage, t } = useI18n();
  const navigate = useNavigate();

  const navItems = [
    { to: "/", label: t("nav.home"), icon: HomeIcon, end: true },
    { to: "/questions", label: t("nav.questions"), icon: LayersIcon, end: false },
    { to: "/visuals", label: t("nav.visuals"), icon: SparklesIcon, end: false },
    { to: "/concepts", label: t("nav.concepts"), icon: LayersIcon, end: false },
    ...(user?.role === "student"
      ? [{ to: "/student", label: t("nav.student"), icon: HomeIcon, end: false }]
      : []),
    ...(user?.role === "teacher" || user?.role === "admin"
      ? [{ to: "/teacher", label: t("nav.teacher"), icon: ShieldIcon, end: false }]
      : []),
    ...(!user
      ? [
          { to: "/student", label: t("nav.student"), icon: HomeIcon, end: false },
          { to: "/teacher", label: t("nav.teacher"), icon: ShieldIcon, end: false },
        ]
      : []),
    { to: "/about", label: t("nav.about"), icon: InfoIcon, end: true },
    { to: "/privacy", label: t("nav.privacy"), icon: ShieldIcon, end: true },
  ];

  async function handleLogout() {
    await logout();
    navigate("/");
  }

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 border-b border-violet-500/20 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              to="/"
              className="inline-flex min-h-11 items-center gap-2.5 text-lg font-bold tracking-tight text-white no-underline"
            >
              <RootTraceMark className="h-9 w-9 shrink-0" />
              <span>RootTrace</span>
            </Link>
            <span className="hidden xl:inline-block">
              <StatusBadge tone="teal">Classes 5–8 · Math Lab</StatusBadge>
            </span>
          </div>

          <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
            {navItems.slice(0, 6).map(({ to, label, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `inline-flex min-h-10 items-center rounded-xl px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-colors ${
                    isActive
                      ? "border border-violet-400/50 bg-violet-600/25 text-white"
                      : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-2">
            <select
              aria-label="Interface language"
              value={language}
              onChange={(e) => setLanguage(e.target.value as AppLanguage)}
              className="min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-2 text-xs text-slate-100"
            >
              <option value="en">EN</option>
              <option value="hi">HI</option>
              <option value="mr">MR</option>
            </select>
            <Link
              to="/settings"
              className="inline-flex min-h-9 items-center rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs text-slate-200 hover:border-violet-400 no-underline"
            >
              {t("nav.settings")}
            </Link>
            {user ? (
              <button
                type="button"
                onClick={() => void handleLogout()}
                className="min-h-9 rounded-lg border border-slate-600 bg-slate-900 px-3 text-xs font-medium text-white hover:border-rose-400"
              >
                {t("nav.logout")}
              </button>
            ) : (
              <Link
                to="/auth"
                className="rt-btn-primary inline-flex min-h-9 items-center rounded-lg px-3.5 text-xs font-semibold no-underline"
              >
                {t("nav.login")}
              </Link>
            )}
          </div>

          <button
            type="button"
            aria-expanded={mobileMenuOpen}
            aria-controls="mobile-nav"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="lg:hidden inline-flex min-h-11 items-center rounded-xl border border-slate-700 bg-slate-900 px-3.5 text-sm font-medium text-slate-100 hover:border-violet-400"
          >
            {mobileMenuOpen ? "Close" : "Menu"}
          </button>
        </div>

        {mobileMenuOpen ? (
          <nav
            id="mobile-nav"
            aria-label="Mobile navigation"
            className="lg:hidden border-t border-slate-800 bg-slate-950 px-4 py-3 space-y-1"
          >
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex min-h-11 items-center gap-2.5 rounded-xl px-3.5 py-2 text-sm font-medium ${
                    isActive
                      ? "bg-violet-600/25 text-white border border-violet-400/50"
                      : "text-slate-300 hover:bg-slate-900 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                <span>{label}</span>
              </NavLink>
            ))}
            <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800">
              <select
                aria-label="Mobile language"
                value={language}
                onChange={(e) => setLanguage(e.target.value as AppLanguage)}
                className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs text-white"
              >
                <option value="en">EN</option>
                <option value="hi">HI</option>
                <option value="mr">MR</option>
              </select>
              <Link
                to="/settings"
                onClick={() => setMobileMenuOpen(false)}
                className="min-h-10 inline-flex items-center rounded-lg border border-slate-700 px-3 text-xs text-slate-200 no-underline"
              >
                {t("nav.settings")}
              </Link>
              {user ? (
                <button
                  type="button"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    void handleLogout();
                  }}
                  className="min-h-10 rounded-lg border border-slate-600 px-3 text-xs text-white"
                >
                  {t("nav.logout")}
                </button>
              ) : (
                <Link
                  to="/auth"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rt-btn-primary min-h-10 inline-flex items-center rounded-lg px-4 text-xs font-semibold no-underline"
                >
                  {t("nav.login")}
                </Link>
              )}
            </div>
          </nav>
        ) : null}
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6 lg:py-8">
        <aside
          aria-label="Workspace navigation"
          className="hidden xl:flex w-56 shrink-0 flex-col justify-between gap-4"
        >
          <div className="space-y-1">
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex min-h-10 items-center gap-3 rounded-xl px-3.5 py-2 text-xs font-medium transition-colors ${
                    isActive
                      ? "border border-violet-400/50 bg-gradient-to-r from-violet-600/35 to-teal-600/20 text-white shadow-sm"
                      : "text-slate-300 hover:bg-slate-900/80 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </div>

          <div className="rt-card rounded-2xl p-4 space-y-2 text-xs">
            <p className="font-semibold uppercase tracking-wider text-teal-300">
              {user ? `${user.role} Workspace` : "Public Demo"}
            </p>
            <p className="text-slate-300 leading-relaxed">
              {user
                ? `Signed in as ${user.display_name}.`
                : "Try anonymous D01–D06 diagnosis or sign in with a synthetic demo account for dashboards."}
            </p>
          </div>
        </aside>

        <main className="flex-1 min-w-0">{children}</main>
      </div>

      <footer className="border-t border-slate-800/80 bg-slate-950/80">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 text-xs text-slate-400 sm:px-6">
          <span>RootTrace — Classes 5–8 Mathematics Diagnostic &amp; Visual Learning Platform</span>
          <div className="flex flex-wrap items-center gap-4">
            <Link to="/about" className="text-slate-300 hover:text-white no-underline">
              {t("nav.about")}
            </Link>
            <Link to="/privacy" className="text-slate-300 hover:text-white no-underline">
              {t("nav.privacy")}
            </Link>
            <span>Rules-first · Gemini disabled by default</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
