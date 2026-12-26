import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import { mapErrorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";
import { authApi, type DemoAccountInfo } from "../lib/platformApi";

export function AuthPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState<"student" | "teacher">("student");
  const [gradeLevel, setGradeLevel] = useState(6);
  const [joinCode, setJoinCode] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [schoolName, setSchoolName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccountInfo[]>([]);

  useEffect(() => {
    void authApi
      .demoAccounts()
      .then(setDemoAccounts)
      .catch(() => setDemoAccounts([]));
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const user =
        mode === "login"
          ? await login(email, password)
          : await register({
              email,
              password,
              display_name: displayName,
              role,
              grade_level: role === "student" ? gradeLevel : undefined,
              join_code: role === "student" && joinCode.trim() ? joinCode.trim() : undefined,
              invite_code: role === "teacher" ? inviteCode.trim() : undefined,
              school_name: role === "teacher" ? schoolName : undefined,
            });
      navigate(user.role === "student" ? "/student" : "/teacher");
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function fillDemo(acc: DemoAccountInfo) {
    setMode("login");
    setEmail(acc.email);
    setPassword(
      acc.role === "teacher"
        ? "TeacherDemo!2026"
        : acc.role === "admin"
          ? "AdminDemo!2026"
          : "StudentDemo!2026"
    );
  }

  return (
    <div className="mx-auto max-w-4xl grid gap-6 lg:grid-cols-12">
      <section className="rt-card lg:col-span-7 rounded-2xl p-6 sm:p-7 space-y-5">
        <div className="flex items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-white">
            {mode === "login" ? "Sign in to RootTrace" : "Create your RootTrace account"}
          </h1>
          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`min-h-9 rounded-lg px-3 text-xs font-medium ${mode === "login" ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`min-h-9 rounded-lg px-3 text-xs font-medium ${mode === "register" ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}
            >
              Register
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" ? (
            <>
              <label className="block space-y-1 text-sm text-slate-200">
                <span>Role</span>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as "student" | "teacher")}
                  className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                >
                  <option value="student">Student (Classes 5–8)</option>
                  <option value="teacher">Teacher / Educator</option>
                </select>
              </label>
              <label className="block space-y-1 text-sm text-slate-200">
                <span>Display name</span>
                <input
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                />
              </label>
              {role === "student" ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  <label className="block space-y-1 text-sm text-slate-200">
                    <span>Class / Grade</span>
                    <select
                      value={gradeLevel}
                      onChange={(e) => setGradeLevel(Number(e.target.value))}
                      className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                    >
                      {[5, 6, 7, 8].map((g) => (
                        <option key={g} value={g}>
                          Class {g}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block space-y-1 text-sm text-slate-200">
                    <span>Class join code (optional)</span>
                    <input
                      placeholder="e.g. 6A-DEMO"
                      value={joinCode}
                      onChange={(e) => setJoinCode(e.target.value)}
                      className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                    />
                  </label>
                </div>
              ) : (
                <div className="space-y-3">
                  <p className="rounded-xl border border-amber-400/40 bg-amber-950/40 p-3 text-xs text-amber-100">
                    Teacher registration requires a single-use invitation code issued by an administrator.
                  </p>
                  <label className="block space-y-1 text-sm text-slate-200">
                    <span>Teacher invitation code</span>
                    <input
                      required
                      placeholder="e.g. RT-TCH-..."
                      value={inviteCode}
                      onChange={(e) => setInviteCode(e.target.value)}
                      className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                    />
                  </label>
                  <label className="block space-y-1 text-sm text-slate-200">
                    <span>School name (optional)</span>
                    <input
                      value={schoolName}
                      onChange={(e) => setSchoolName(e.target.value)}
                      className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                    />
                  </label>
                </div>
              )}
            </>
          ) : null}

          <label className="block space-y-1 text-sm text-slate-200">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
            />
          </label>
          <label className="block space-y-1 text-sm text-slate-200">
            <span>Password</span>
            <input
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
            />
          </label>

          {error ? (
            <p role="alert" className="rounded-xl border border-rose-400/50 bg-rose-950/60 p-3 text-sm text-rose-100">
              {error}
            </p>
          ) : null}

          <button
            type="submit"
            disabled={busy}
            className="rt-btn-primary w-full min-h-11 rounded-xl px-5 font-semibold"
          >
            {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>

        <p className="text-xs text-slate-400">
          Student accounts start with consent status <code>parental_consent_pending</code> until school/guardian verification is configured. No real student data should be entered in local demo mode.
        </p>
      </section>

      <aside className="rt-card lg:col-span-5 rounded-2xl p-6 space-y-4">
        <div className="space-y-2">
          <StatusBadge tone="amber">Synthetic demo accounts</StatusBadge>
          <h2 className="text-lg font-semibold text-white">Try the platform quickly</h2>
          <p className="text-xs text-slate-300">
            Demo accounts contain synthetic activity only so you can inspect the student and teacher portals without creating real student records.
          </p>
        </div>

        <div className="space-y-2.5">
          {demoAccounts.map((acc) => (
            <button
              key={acc.email}
              type="button"
              onClick={() => fillDemo(acc)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 p-3.5 text-left hover:border-violet-400 transition-colors"
            >
              <p className="text-sm font-semibold text-white">{acc.label}</p>
              <p className="text-xs text-slate-400">{acc.email}</p>
            </button>
          ))}
        </div>
        {demoAccounts.length === 0 ? (
          <p className="text-xs text-slate-400">Demo quick-fill is disabled in production.</p>
        ) : null}
      </aside>
    </div>
  );
}
