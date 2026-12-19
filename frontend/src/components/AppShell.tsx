import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { HomeIcon, InfoIcon, LayersIcon, RootTraceMark, ShieldIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";

const NAV_ITEMS = [
  { to: "/", label: "Home", icon: HomeIcon, end: true },
  { to: "/questions", label: "Questions", icon: LayersIcon, end: false },
  { to: "/about", label: "About", icon: InfoIcon, end: true },
  { to: "/privacy", label: "Privacy", icon: ShieldIcon, end: true },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 border-b border-violet-500/20 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              to="/"
              className="inline-flex min-h-11 items-center gap-2.5 text-lg font-bold tracking-tight text-white no-underline"
            >
              <RootTraceMark className="h-9 w-9 shrink-0" />
              <span>RootTrace</span>
            </Link>
            <span className="hidden sm:inline-block">
              <StatusBadge tone="indigo">Math Diagnosis &amp; Learning</StatusBadge>
            </span>
          </div>

          <nav aria-label="Primary" className="hidden md:flex items-center gap-1.5">
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `inline-flex min-h-11 items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "border border-violet-400/50 bg-violet-600/25 text-white"
                      : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          <button
            type="button"
            aria-expanded={mobileMenuOpen}
            aria-controls="mobile-nav"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="md:hidden inline-flex min-h-11 items-center rounded-xl border border-slate-700 bg-slate-900 px-3.5 text-sm font-medium text-slate-100 hover:border-violet-400"
          >
            {mobileMenuOpen ? "Close" : "Menu"}
          </button>
        </div>

        {mobileMenuOpen ? (
          <nav
            id="mobile-nav"
            aria-label="Mobile navigation"
            className="md:hidden border-t border-slate-800 bg-slate-950 px-4 py-3 space-y-1"
          >
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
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
          </nav>
        ) : null}
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6 lg:py-8">
        <aside
          aria-label="Workspace navigation"
          className="hidden lg:flex w-56 shrink-0 flex-col justify-between"
        >
          <div className="space-y-1.5">
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex min-h-11 items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "border border-violet-400/50 bg-gradient-to-r from-violet-600/35 to-blue-600/20 text-white shadow-sm"
                      : "text-slate-300 hover:bg-slate-900/80 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </div>

          <div className="rt-card rounded-2xl p-4 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              RootTrace MVP
            </p>
            <p className="text-sm font-medium text-slate-100 leading-snug">
              Find the idea behind the answer.
            </p>
            <p className="text-xs text-slate-300">
              Stateless checks. Zero accounts or stored history.
            </p>
          </div>
        </aside>

        <main className="min-w-0 flex-1">{children}</main>
      </div>
    </div>
  );
}
