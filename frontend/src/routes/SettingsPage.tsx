import { useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../lib/auth";
import { useI18n, type AppLanguage } from "../lib/i18n";
import { authApi, teacherApi } from "../lib/platformApi";

export function SettingsPage() {
  const { user, refresh } = useAuth();
  const { language, setLanguage, t } = useI18n();
  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [gradeLevel, setGradeLevel] = useState(user?.grade_level ?? 6);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [verifierInfo, setVerifierInfo] = useState<{
    enabled: boolean;
    configured: boolean;
    real_student_data_allowed: boolean;
    note: string;
  } | null>(null);

  useEffect(() => {
    void teacherApi
      .verifierStatus()
      .then(setVerifierInfo)
      .catch(() => setVerifierInfo(null));
  }, []);

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    if (!user) return;
    setStatusMsg(null);
    await authApi.updatePreferences({
      display_name: displayName,
      preferred_language: language,
      grade_level: user.role === "student" ? gradeLevel : undefined,
    });
    await refresh();
    setStatusMsg("Profile and language preferences saved.");
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <h1 className="text-2xl font-bold text-white">{t("nav.settings")}</h1>
        <div className="space-y-2">
          <label className="block text-sm text-slate-200">
            Interface language
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value as AppLanguage)}
              className="mt-1 w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
            >
              <option value="en">English (EN)</option>
              <option value="hi">हिन्दी (HI)</option>
              <option value="mr">मराठी (MR)</option>
            </select>
          </label>
          <p className="text-xs text-slate-400">{t("lang.note")}</p>
        </div>

        {user ? (
          <form onSubmit={saveProfile} className="space-y-4 pt-2 border-t border-slate-800">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge tone="indigo">{user.role}</StatusBadge>
              {user.is_demo ? <StatusBadge tone="amber">Synthetic Demo Account</StatusBadge> : null}
              {user.consent_status ? (
                <StatusBadge tone={user.consent_status === "demo_synthetic" ? "teal" : "amber"}>
                  Consent: {user.consent_status}
                </StatusBadge>
              ) : null}
            </div>
            <label className="block text-sm text-slate-200">
              Display name
              <input
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="mt-1 w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
              />
            </label>
            {user.role === "student" ? (
              <label className="block text-sm text-slate-200">
                Grade level
                <select
                  value={gradeLevel}
                  onChange={(e) => setGradeLevel(Number(e.target.value))}
                  className="mt-1 w-full min-h-11 rounded-xl border border-slate-700 bg-slate-900 px-3 text-white"
                >
                  {[5, 6, 7, 8].map((g) => (
                    <option key={g} value={g}>
                      Class {g}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
            <button type="submit" className="rt-btn-primary min-h-11 rounded-xl px-5 font-semibold">
              Save preferences
            </button>
            {statusMsg ? <p className="text-sm text-teal-200">{statusMsg}</p> : null}
          </form>
        ) : (
          <p className="text-sm text-slate-400">
            Language preference applies immediately. Sign in to save profile preferences to your account.
          </p>
        )}
      </section>

      {verifierInfo ? (
        <section className="rt-card rounded-2xl p-6 space-y-2">
          <h2 className="text-lg font-semibold text-white">Diagnostic Engine &amp; AI Verifier Status</h2>
          <div className="flex flex-wrap gap-2">
            <StatusBadge tone="green">Primary: Deterministic Rules</StatusBadge>
            <StatusBadge tone={verifierInfo.enabled ? "indigo" : "amber"}>
              Gemini verifier: {verifierInfo.enabled ? "Enabled" : "Disabled (default)"}
            </StatusBadge>
          </div>
          <p className="text-xs text-slate-300">{verifierInfo.note}</p>
        </section>
      ) : null}
    </div>
  );
}
