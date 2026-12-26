import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ErrorState, LoadingState } from "../../components/FeedbackStates";
import { StatusBadge } from "../../components/StatusBadge";
import { mapErrorMessage } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { adminApi, teacherApi, type TeacherOverviewData } from "../../lib/platformApi";

type TTab = "overview" | "classes" | "insights" | "assignments" | "review" | "studio" | "reports" | "admin";

export function TeacherDashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState<TTab>("overview");
  const [overview, setOverview] = useState<TeacherOverviewData | null>(null);
  const [insights, setInsights] = useState<{
    disclaimer: string;
    evidence_supported_patterns: { misconception_code: string; name: string; count: number; status: string }[];
    tentative_patterns: { misconception_code: string; name: string; count: number; status: string }[];
    topics_needing_revision: { topic_id: number; topic_title: string; grade_level: number; attempts: number; incorrect_attempts: number }[];
  } | null>(null);
  const [assignments, setAssignments] = useState<
    { id: number; class_id: number; class_name: string; title: string; difficulty: string; question_codes: string[] }[]
  >([]);
  const [reviews, setReviews] = useState<
    {
      attempt_id: number;
      diagnosis_result_id: number;
      student_id: number;
      student_name: string;
      question_code: string;
      stem: string;
      selected_option_key: string | null;
      is_correct: boolean | null;
      outcome: string;
      created_at: string;
      redacted_explanation: string;
      evidence: { id: number; misconception_code: string; quote: string }[];
      feedback: { id: number; verdict: string; comment: string }[];
    }[]
  >([]);
  const [latestPerPairOnly, setLatestPerPairOnly] = useState(false);
  const [selectedClassId, setSelectedClassId] = useState<number | null>(null);
  const [roster, setRoster] = useState<
    { id: number; display_name: string; email: string; questions_attempted: number; questions_correct: number; exercises_completed: number; evidence_findings: number }[]
  >([]);
  const [pendingInvites, setPendingInvites] = useState<
    { membership_id: number; student_id: number; display_name: string; email: string; status: string; invited_at: string }[]
  >([]);
  const [adminOverview, setAdminOverview] = useState<{
    users_by_role: Record<string, number>;
    edges_by_status: Record<string, number>;
    invites_total: number;
    invites_unused: number;
    safety_terms_status: string;
    safety_terms_count: number;
  } | null>(null);
  const [adminUsers, setAdminUsers] = useState<
    { id: number; email: string; display_name: string; role: string; is_demo: boolean; is_active: boolean }[]
  >([]);
  const [adminInvites, setAdminInvites] = useState<
    { id: number; email_hint: string; school_name: string; used: boolean; expires_at: string }[]
  >([]);
  const [adminCatalog, setAdminCatalog] = useState<Record<string, Record<string, number>> | null>(null);
  const [inviteEmailHint, setInviteEmailHint] = useState("");
  const [inviteSchool, setInviteSchool] = useState("");
  const [issuedInviteCode, setIssuedInviteCode] = useState<string | null>(null);

  // Form states
  const [newClassName, setNewClassName] = useState("");
  const [newClassGrade, setNewClassGrade] = useState(6);
  const [enrollEmail, setEnrollEmail] = useState("");
  const [asgTitle, setAsgTitle] = useState("");
  const [asgCodes, setAsgCodes] = useState("D01,D02,DEC-5-02");
  const [feedbackComment, setFeedbackComment] = useState<Record<number, string>>({});
  const [genKind, setGenKind] = useState<"equivalent_fraction" | "percent_of" | "linear_equation" | "cuboid_volume">("equivalent_fraction");
  const [genSeed, setGenSeed] = useState(42);
  const [generated, setGenerated] = useState<{
    topic_slug: string;
    grade_level: number;
    difficulty: "easy" | "medium" | "hard";
    stem: string;
    check_expr: string;
    options: Record<string, unknown>[];
    hint: string;
    solution_explanation: string;
    expected_reasoning: string;
    validation_note: string;
  } | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [ov, ins, asgs, revs] = await Promise.all([
        teacherApi.overview(),
        teacherApi.insights(),
        teacherApi.assignments(),
        teacherApi.reviews(),
      ]);
      setOverview(ov);
      setInsights(ins);
      setAssignments(asgs);
      setReviews(revs);
      if (user?.role === "admin") {
        const [aov, aus, ainv, acat] = await Promise.all([
          adminApi.overview(),
          adminApi.users(),
          adminApi.invites(),
          adminApi.catalogSummary(),
        ]);
        setAdminOverview(aov);
        setAdminUsers(aus);
        setAdminInvites(ainv);
        setAdminCatalog(acat);
      }
      if (ov.classes.length > 0 && selectedClassId === null) {
        setSelectedClassId(ov.classes[0].id);
      }
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!authLoading && user && (user.role === "teacher" || user.role === "admin")) {
      void loadAll();
    } else if (!authLoading) {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authLoading, user?.id]);

  useEffect(() => {
    if (selectedClassId && user && (user.role === "teacher" || user.role === "admin")) {
      void teacherApi.classStudents(selectedClassId).then(setRoster).catch(() => setRoster([]));
      void teacherApi.classInvitations(selectedClassId).then(setPendingInvites).catch(() => setPendingInvites([]));
    }
  }, [selectedClassId, user]);

  if (authLoading || loading) return <LoadingState message="Loading Teacher Hub..." />;

  if (!user || (user.role !== "teacher" && user.role !== "admin")) {
    return (
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <h1 className="text-2xl font-bold text-white">Teacher Insights &amp; Class Hub</h1>
        <p className="text-slate-300">
          Sign in with an authorized teacher account to manage classes, review student explanations, create assignments, generate draft questions, and download cohort reports.
        </p>
        <Link to="/auth" className="rt-btn-primary inline-flex min-h-11 items-center rounded-xl px-5 font-semibold no-underline">
          Sign in / Demo teacher
        </Link>
      </section>
    );
  }

  if (error || !overview) return <ErrorState message={error ?? "Unable to load teacher data."} />;

  async function handleCreateClass(e: React.FormEvent) {
    e.preventDefault();
    if (!newClassName.trim()) return;
    try {
      const created = await teacherApi.createClass({ name: newClassName.trim(), grade_level: newClassGrade });
      setNewClassName("");
      setToast(`Created class "${created.name}" with join code ${created.join_code}.`);
      await loadAll();
      setSelectedClassId(created.id);
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleAddStudent(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedClassId || !enrollEmail.trim()) return;
    try {
      const res = await teacherApi.addStudent(selectedClassId, enrollEmail.trim());
      setEnrollEmail("");
      setRoster(await teacherApi.classStudents(selectedClassId));
      setPendingInvites(await teacherApi.classInvitations(selectedClassId));
      setToast(res.note || "Invitation sent; awaiting student acceptance.");
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleCreateAssignment(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedClassId || !asgTitle.trim()) return;
    const codes = asgCodes.split(",").map((c) => c.trim()).filter(Boolean);
    try {
      await teacherApi.createAssignment({
        class_id: selectedClassId,
        title: asgTitle.trim(),
        difficulty: "medium",
        question_codes: codes,
      });
      setAsgTitle("");
      setToast("Assignment created.");
      await loadAll();
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleFeedback(diagId: number, verdict: "useful" | "incorrect" | "needs_review") {
    try {
      await teacherApi.submitReview({
        diagnosis_result_id: diagId,
        verdict,
        comment: feedbackComment[diagId] ?? "",
      });
      setToast("Teacher review saved for human review.");
      await loadAll();
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleGenerate() {
    try {
      const res = await teacherApi.generateQuestion({
        topic_kind: genKind,
        grade_level: genKind === "equivalent_fraction" ? 6 : genKind === "percent_of" || genKind === "linear_equation" ? 7 : 8,
        difficulty: "medium",
        seed: genSeed,
      });
      setGenerated(res);
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleSaveGenerated() {
    if (!generated) return;
    try {
      const saved = await teacherApi.saveQuestion({
        topic_slug: generated.topic_slug,
        grade_level: generated.grade_level,
        difficulty: generated.difficulty,
        stem: generated.stem,
        options: generated.options,
        check_expr: generated.check_expr,
        hint: generated.hint,
        solution_explanation: generated.solution_explanation,
        expected_reasoning: generated.expected_reasoning,
      });
      setToast(`Saved ${saved.code} as draft awaiting educator review.`);
      setGenerated(null);
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleCreateTeacherInvite(e: React.FormEvent) {
    e.preventDefault();
    try {
      const res = await adminApi.createInvite({
        email_hint: inviteEmailHint.trim(),
        school_name: inviteSchool.trim(),
        expires_days: 14,
      });
      setIssuedInviteCode(res.invite_code);
      setInviteEmailHint("");
      setInviteSchool("");
      setToast("Teacher invitation created. Share the code once via a trusted channel.");
      await loadAll();
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  async function handleToggleUser(userId: number, currentActive: boolean) {
    try {
      await adminApi.updateUserStatus(userId, !currentActive);
      setToast("User account status updated.");
      await loadAll();
    } catch (err: unknown) {
      setToast(mapErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-bold text-white">Teacher Hub</h1>
            {overview.is_demo ? <StatusBadge tone="amber">Synthetic Demo Cohort</StatusBadge> : null}
          </div>
          <Link to="/concepts" className="min-h-10 inline-flex items-center rounded-xl border border-violet-400/50 px-3.5 text-xs text-violet-100 no-underline">
            Review Concept Map
          </Link>
        </div>
        {toast ? (
          <p role="status" className="rounded-xl border border-teal-400/50 bg-teal-950/50 px-3.5 py-2 text-xs text-teal-100">
            {toast}
          </p>
        ) : null}

        <div role="tablist" aria-label="Teacher hub sections" className="flex flex-wrap gap-2">
          {(
            [
              ["overview", "Overview"],
              ["classes", "Classes & Roster"],
              ["insights", "Class Insights"],
              ["assignments", "Assignments"],
              ["review", `Teacher Review (${reviews.length})`],
              ["studio", "Question Studio"],
              ["reports", "Reports"],
              ...(user.role === "admin" ? [["admin", "Admin Console"] as [TTab, string]] : []),
            ] as [TTab, string][]
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={tab === k}
              onClick={() => setTab(k)}
              className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${tab === k ? "border-violet-400 bg-violet-600/30 text-white" : "border-slate-700 bg-slate-900/70 text-slate-300"}`}
            >
              {label}
            </button>
          ))}
        </div>
      </section>

      {tab === "overview" ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-5">
            {[
              { label: "Classes", value: overview.counts.classes },
              { label: "Students", value: overview.counts.students },
              { label: "Attempts", value: overview.counts.attempts },
              { label: "Evidence Findings", value: overview.counts.evidence_supported_findings },
              { label: "Tentative Patterns", value: overview.counts.tentative_patterns },
            ].map((s) => (
              <div key={s.label} className="rt-card rounded-2xl p-4">
                <p className="text-xs text-slate-400">{s.label}</p>
                <p className="text-2xl font-bold text-white">{s.value}</p>
              </div>
            ))}
          </div>
          <div className="rt-card rounded-2xl p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Your Classes</h2>
            <div className="grid gap-3 md:grid-cols-2">
              {overview.classes.map((c) => (
                <div key={c.id} className="rounded-xl border border-slate-700 bg-slate-900/70 p-4 flex items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-white">{c.name}</p>
                    <p className="text-xs text-slate-400">
                      Class {c.grade_level} · Join code: <code>{c.join_code}</code>
                    </p>
                  </div>
                  <StatusBadge tone="indigo">{c.student_count} students</StatusBadge>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {tab === "classes" ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <section className="rt-card lg:col-span-5 rounded-2xl p-5 space-y-4">
            <h2 className="text-lg font-semibold text-white">Create Class</h2>
            <form onSubmit={handleCreateClass} className="space-y-3">
              <input required placeholder="e.g. Class 7A Maths" value={newClassName} onChange={(e) => setNewClassName(e.target.value)} className="w-full min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white" />
              <select value={newClassGrade} onChange={(e) => setNewClassGrade(Number(e.target.value))} className="w-full min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white">
                {[5, 6, 7, 8].map((g) => (
                  <option key={g} value={g}>Class {g}</option>
                ))}
              </select>
              <button type="submit" className="rt-btn-primary min-h-10 rounded-xl px-4 text-sm font-semibold">
                Create Class
              </button>
            </form>
            <div className="space-y-2 pt-3 border-t border-slate-800">
              {overview.classes.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedClassId(c.id)}
                  className={`w-full rounded-xl border p-3 text-left text-xs ${selectedClassId === c.id ? "border-teal-400 bg-teal-950/30 text-white" : "border-slate-700 bg-slate-900/70 text-slate-300"}`}
                >
                  <span className="font-semibold block">{c.name}</span>
                  <span>Join code: {c.join_code} · {c.student_count} students</span>
                </button>
              ))}
            </div>
          </section>

          <section className="rt-card lg:col-span-7 rounded-2xl p-5 space-y-4">
            <h2 className="text-lg font-semibold text-white">Class Roster</h2>
            <form onSubmit={handleAddStudent} className="flex flex-wrap gap-2">
              <input type="email" required placeholder="student.email@school.local" value={enrollEmail} onChange={(e) => setEnrollEmail(e.target.value)} className="flex-1 min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white" />
              <button type="submit" className="min-h-10 rounded-xl bg-teal-600 px-4 text-sm font-semibold text-white">Send invite</button>
            </form>
            <p className="text-xs text-slate-400">Email invitations stay pending until the student accepts. Student attempts and explanations are hidden while pending.</p>
            <div className="space-y-2">
              {roster.map((s) => (
                <div key={s.id} className="rounded-xl border border-slate-700 bg-slate-900/75 p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div>
                    <p className="font-semibold text-white">{s.display_name}</p>
                    <p className="text-slate-400">{s.email}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <StatusBadge tone="indigo">{s.questions_correct}/{s.questions_attempted} correct</StatusBadge>
                    <StatusBadge tone="teal">{s.exercises_completed} exercises</StatusBadge>
                    <StatusBadge tone="amber">{s.evidence_findings} findings</StatusBadge>
                  </div>
                </div>
              ))}
              {roster.length === 0 ? <p className="text-xs text-slate-400">No active students enrolled yet.</p> : null}
            </div>
            {pendingInvites.length > 0 ? (
              <div className="pt-3 border-t border-slate-800 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">Pending / Declined Invitations</h3>
                {pendingInvites.map((inv) => (
                  <div key={inv.membership_id} className="rounded-lg border border-slate-700/80 bg-slate-950/60 p-2.5 flex items-center justify-between gap-2 text-xs">
                    <span className="text-slate-200">{inv.display_name} ({inv.email})</span>
                    <StatusBadge tone={inv.status === "pending" ? "amber" : "red"}>{inv.status}</StatusBadge>
                  </div>
                ))}
              </div>
            ) : null}
          </section>
        </div>
      ) : null}

      {tab === "insights" && insights ? (
        <div className="space-y-5">
          <div className="rounded-xl border border-amber-400/40 bg-amber-950/40 p-3.5 text-xs text-amber-100">
            {insights.disclaimer}
          </div>
          <div className="grid gap-6 md:grid-cols-2">
            <section className="rt-card rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">Evidence-Supported Patterns</h2>
              {insights.evidence_supported_patterns.map((p) => (
                <div key={p.misconception_code} className="space-y-1 text-xs">
                  <div className="flex justify-between text-slate-200">
                    <span>{p.misconception_code}: {p.name}</span>
                    <span>{p.count}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-violet-500" style={{ width: `${Math.min(100, p.count * 25)}%` }} />
                  </div>
                </div>
              ))}
            </section>
            <section className="rt-card rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">Tentative Patterns (Unconfirmed)</h2>
              {insights.tentative_patterns.map((p) => (
                <div key={p.misconception_code} className="space-y-1 text-xs">
                  <div className="flex justify-between text-slate-200">
                    <span>{p.misconception_code}: {p.name}</span>
                    <span>{p.count}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-amber-500" style={{ width: `${Math.min(100, p.count * 25)}%` }} />
                  </div>
                </div>
              ))}
            </section>
          </div>
        </div>
      ) : null}

      {tab === "assignments" ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <form onSubmit={handleCreateAssignment} className="rt-card lg:col-span-5 rounded-2xl p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Create Assignment</h2>
            <select value={selectedClassId ?? ""} onChange={(e) => setSelectedClassId(Number(e.target.value))} className="w-full min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white">
              {overview.classes.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <input required placeholder="Assignment title" value={asgTitle} onChange={(e) => setAsgTitle(e.target.value)} className="w-full min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white" />
            <input required placeholder="Question codes (comma separated)" value={asgCodes} onChange={(e) => setAsgCodes(e.target.value)} className="w-full min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white" />
            <button type="submit" className="rt-btn-primary min-h-10 rounded-xl px-4 text-sm font-semibold">Assign Practice</button>
          </form>
          <section className="rt-card lg:col-span-7 rounded-2xl p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Active Assignments</h2>
            {assignments.map((a) => (
              <div key={a.id} className="rounded-xl border border-slate-700 bg-slate-900/75 p-4 text-xs space-y-1">
                <p className="font-semibold text-white text-sm">{a.title}</p>
                <p className="text-slate-400">{a.class_name} · Difficulty: {a.difficulty}</p>
                <p className="text-violet-200">Questions: {a.question_codes.join(", ")}</p>
              </div>
            ))}
          </section>
        </div>
      ) : null}

      {tab === "review" ? (
        <div className="space-y-4">
          <div className="rt-card rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <p className="text-slate-300">
              Showing every genuine persisted student attempt with an explanation. Repeated
              submissions are kept separately in learning history with their own attempt ID and
              timestamp.
            </p>
            <label className="inline-flex items-center gap-2 text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={latestPerPairOnly}
                onChange={(e) => setLatestPerPairOnly(e.target.checked)}
                className="accent-violet-500"
              />
              Latest attempt per student &amp; question only
            </label>
          </div>
          {(latestPerPairOnly
            ? reviews.filter(
                (r, idx, arr) =>
                  arr.findIndex(
                    (x) => x.student_id === r.student_id && x.question_code === r.question_code
                  ) === idx
              )
            : reviews
          ).map((r) => (
            <div key={r.diagnosis_result_id} className="rt-card rounded-2xl p-5 space-y-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <span className="font-semibold text-white text-sm block">
                    {r.student_name} · {r.question_code}
                  </span>
                  <span className="text-slate-400">
                    Attempt #{r.attempt_id} · Diagnosis #{r.diagnosis_result_id} ·{" "}
                    {new Date(r.created_at).toLocaleString()}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <StatusBadge tone={r.is_correct ? "green" : "amber"}>
                    {r.is_correct ? "Answer correct" : "Answer incorrect"}
                  </StatusBadge>
                  <StatusBadge tone="indigo">{r.evidence.length} quote(s)</StatusBadge>
                </div>
              </div>
              <p className="text-slate-300">{r.stem}</p>
              <div className="rounded-lg bg-slate-950 p-3 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Student explanation (redacted) · {r.outcome.replace(/_/g, " ")}
                </p>
                <p className="text-slate-200 italic">&ldquo;{r.redacted_explanation}&rdquo;</p>
              </div>
              {r.evidence.map((ev) => (
                <p key={ev.id} className="text-amber-200">
                  {ev.misconception_code}:{" "}
                  <mark className="rounded bg-amber-500/30 px-1 text-amber-100">{ev.quote}</mark>
                </p>
              ))}
              <input
                placeholder="Optional teacher comment (stored for human review)"
                value={feedbackComment[r.diagnosis_result_id] ?? ""}
                onChange={(e) =>
                  setFeedbackComment((prev) => ({
                    ...prev,
                    [r.diagnosis_result_id]: e.target.value,
                  }))
                }
                className="w-full min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-3 text-white"
              />
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void handleFeedback(r.diagnosis_result_id, "useful")}
                  className="min-h-8 rounded-lg border border-emerald-500/50 bg-emerald-950/60 px-3 text-emerald-100"
                >
                  Useful
                </button>
                <button
                  type="button"
                  onClick={() => void handleFeedback(r.diagnosis_result_id, "incorrect")}
                  className="min-h-8 rounded-lg border border-rose-500/50 bg-rose-950/60 px-3 text-rose-100"
                >
                  Incorrect
                </button>
                <button
                  type="button"
                  onClick={() => void handleFeedback(r.diagnosis_result_id, "needs_review")}
                  className="min-h-8 rounded-lg border border-amber-500/50 bg-amber-950/60 px-3 text-amber-100"
                >
                  Needs Review
                </button>
              </div>
              {r.feedback.length > 0 ? (
                <p className="text-slate-400">
                  Previous feedback:{" "}
                  {r.feedback
                    .map((f) => `${f.verdict}${f.comment ? ` (${f.comment})` : ""}`)
                    .join(" · ")}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}

      {tab === "studio" ? (
        <div className="rt-card rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-white">Draft Question Generator (Offline Template)</h2>
          <p className="text-xs text-slate-300">Generates mathematically verified templates locally with zero external LLM calls. Saved items always enter as <code>draft</code> awaiting educator review.</p>
          <div className="flex flex-wrap gap-3">
            <select value={genKind} onChange={(e) => setGenKind(e.target.value as typeof genKind)} className="min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white">
              <option value="equivalent_fraction">Equivalent Fraction</option>
              <option value="percent_of">Percentage of Quantity</option>
              <option value="linear_equation">Two-Step Linear Equation</option>
              <option value="cuboid_volume">Cuboid Volume</option>
            </select>
            <input type="number" value={genSeed} onChange={(e) => setGenSeed(Number(e.target.value))} className="w-28 min-h-10 rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm text-white" />
            <button type="button" onClick={() => void handleGenerate()} className="rt-btn-primary min-h-10 rounded-xl px-4 text-sm font-semibold">Generate Draft</button>
          </div>
          {generated ? (
            <div className="rounded-xl border border-teal-500/40 bg-slate-900/80 p-4 space-y-2 text-sm">
              <p className="font-bold text-white">{generated.stem}</p>
              <p className="text-xs text-slate-300">Hint: {generated.hint}</p>
              <p className="text-xs text-teal-200">{generated.solution_explanation}</p>
              <p className="text-xs text-amber-200">{generated.validation_note}</p>
              <button type="button" onClick={() => void handleSaveGenerated()} className="min-h-9 rounded-lg bg-teal-600 px-4 text-xs font-semibold text-white">
                Validate &amp; Save as Draft
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {tab === "reports" ? (
        <div className="rt-card rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-white">Downloadable Classroom Reports</h2>
          <p className="text-xs text-slate-300">Reports exclude tentative patterns from confirmed misconception counts and never include safety-stop text.</p>
          <div className="space-y-2.5">
            {overview.classes.map((c) => (
              <div key={c.id} className="rounded-xl border border-slate-700 bg-slate-900/75 p-4 flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-white text-sm">{c.name}</span>
                <div className="flex gap-2">
                  <a href={`/api/v1/reports/teacher/class/${c.id}?format=csv`} className="min-h-9 inline-flex items-center rounded-lg border border-teal-400/50 bg-teal-950/60 px-3 text-xs text-teal-100 no-underline">
                    Download CSV
                  </a>
                  <a href={`/api/v1/reports/teacher/class/${c.id}?format=json`} className="min-h-9 inline-flex items-center rounded-lg border border-violet-400/50 bg-violet-950/60 px-3 text-xs text-violet-100 no-underline">
                    View JSON
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {tab === "admin" && user.role === "admin" && adminOverview ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rt-card rounded-2xl p-4">
              <p className="text-xs text-slate-400">Safety Terms</p>
              <p className="text-lg font-bold text-amber-200">{adminOverview.safety_terms_status} ({adminOverview.safety_terms_count})</p>
            </div>
            <div className="rt-card rounded-2xl p-4">
              <p className="text-xs text-slate-400">Unused Teacher Invites</p>
              <p className="text-2xl font-bold text-white">{adminOverview.invites_unused}</p>
            </div>
            <div className="rt-card rounded-2xl p-4">
              <p className="text-xs text-slate-400">Draft Edges</p>
              <p className="text-2xl font-bold text-amber-200">{adminOverview.edges_by_status.draft ?? 0}</p>
            </div>
            <div className="rt-card rounded-2xl p-4">
              <p className="text-xs text-slate-400">Approved Edges</p>
              <p className="text-2xl font-bold text-emerald-300">{adminOverview.edges_by_status.approved ?? 0}</p>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <section className="rt-card lg:col-span-5 rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">Issue Teacher Invite</h2>
              <form onSubmit={handleCreateTeacherInvite} className="space-y-2.5">
                <input placeholder="Email restriction (optional)" value={inviteEmailHint} onChange={(e) => setInviteEmailHint(e.target.value)} className="w-full min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-3 text-xs text-white" />
                <input placeholder="School name (optional)" value={inviteSchool} onChange={(e) => setInviteSchool(e.target.value)} className="w-full min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-3 text-xs text-white" />
                <button type="submit" className="rt-btn-primary min-h-10 rounded-xl px-4 text-xs font-semibold">Generate Single-Use Invite</button>
              </form>
              {issuedInviteCode ? (
                <p className="rounded-lg border border-teal-400/50 bg-teal-950/50 p-3 text-xs text-teal-100">
                  Invite code (shown once): <code className="font-bold text-white">{issuedInviteCode}</code>
                </p>
              ) : null}
              <div className="space-y-1.5 pt-2">
                {adminInvites.map((inv) => (
                  <div key={inv.id} className="rounded-lg border border-slate-700/80 bg-slate-950/60 p-2.5 flex items-center justify-between text-xs">
                    <span className="text-slate-300">{inv.email_hint || "Any email"} · {inv.school_name || "School"}</span>
                    <StatusBadge tone={inv.used ? "green" : "amber"}>{inv.used ? "used" : "active"}</StatusBadge>
                  </div>
                ))}
              </div>
            </section>

            <section className="rt-card lg:col-span-7 rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">User Management</h2>
              <div className="space-y-2">
                {adminUsers.map((u) => (
                  <div key={u.id} className="rounded-lg border border-slate-700/80 bg-slate-950/60 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div>
                      <p className="font-semibold text-white">{u.display_name} ({u.role})</p>
                      <p className="text-slate-400">{u.email}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge tone={u.is_active ? "green" : "red"}>{u.is_active ? "active" : "disabled"}</StatusBadge>
                      {u.id !== user.id ? (
                        <button type="button" onClick={() => void handleToggleUser(u.id, u.is_active)} className="min-h-8 rounded-lg border border-slate-600 px-2.5 text-slate-200">
                          {u.is_active ? "Disable" : "Enable"}
                        </button>
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {adminCatalog ? (
            <section className="rt-card rounded-2xl p-5 space-y-2 text-xs">
              <h2 className="text-lg font-semibold text-white">Catalogue Review Status</h2>
              <div className="grid gap-2 sm:grid-cols-3">
                {Object.entries(adminCatalog).map(([key, counts]) => (
                  <div key={key} className="rounded-lg border border-slate-700 bg-slate-950/60 p-3">
                    <p className="font-semibold capitalize text-white">{key}</p>
                    <p className="text-slate-300">
                      {Object.entries(counts).map(([st, cnt]) => `${st}: ${cnt}`).join(" · ")}
                    </p>
                  </div>
                ))}
              </div>
            </section>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
