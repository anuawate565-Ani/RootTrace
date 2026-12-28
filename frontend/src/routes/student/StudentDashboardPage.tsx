import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PracticeTree } from "./PracticeTree";
import { ErrorState, LoadingState } from "../../components/FeedbackStates";
import { StatusBadge } from "../../components/StatusBadge";
import { mapErrorMessage } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import {
  catalogApi,
  studentApi,
  type CatalogQuestionSummary,
  type JournalEntry,
  type StudentDashboardData,
  type StudentProgressData,
  type TopicItem,
} from "../../lib/platformApi";

type Tab = "overview" | "learn" | "progress" | "journal" | "history";

export function StudentDashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState<Tab>("overview");
  const [dashboard, setDashboard] = useState<StudentDashboardData | null>(null);
  const [progress, setProgress] = useState<StudentProgressData | null>(null);
  const [journal, setJournal] = useState<JournalEntry[]>([]);
  const [history, setHistory] = useState<{
    question_attempts: { id: number; question_code: string; stem: string; is_correct: boolean | null; outcome: string; redacted_explanation: string | null; created_at: string }[];
    exercise_attempts: { id: number; exercise_code: string; exercise_title: string; attempt_number: number; is_correct: boolean; created_at: string }[];
  } | null>(null);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [questions, setQuestions] = useState<CatalogQuestionSummary[]>([]);
  const [gradeFilter, setGradeFilter] = useState<number>(6);
  const [topicFilter, setTopicFilter] = useState<string>("");
  const [goalPeriod, setGoalPeriod] = useState<"daily" | "weekly">("daily");
  const [goalTarget, setGoalTarget] = useState(4);
  const [goalLabel, setGoalLabel] = useState("");
  const [invitations, setInvitations] = useState<
    {
      membership_id: number;
      class_id: number;
      class_name: string;
      grade_level: number;
      teacher_name: string;
      status: string;
      invited_at: string;
    }[]
  >([]);
  const [joinCodeInput, setJoinCodeInput] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [tList, qList] = await Promise.all([catalogApi.topics(), catalogApi.questions()]);
      setTopics(tList);
      setQuestions(qList);
      if (user?.role === "student") {
        const [d, p, j, h, invs] = await Promise.all([
          studentApi.dashboard(),
          studentApi.progress(),
          studentApi.journal(),
          studentApi.history(),
          studentApi.invitations(),
        ]);
        setDashboard(d);
        setProgress(p);
        setJournal(j);
        setHistory(h);
        setInvitations(invs);
      }
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!authLoading) void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authLoading, user?.id]);

  if (authLoading || loading) return <LoadingState message="Loading Student Hub..." />;

  if (!user || user.role !== "student") {
    return (
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <h1 className="text-2xl font-bold text-white">Student Learning Hub</h1>
        <p className="text-slate-300">
          Sign in with a student account to persist your progress, Mistake Journal, learning goals, and badges. You can also browse the expanded Classes 5–8 questions or try the 3D Visual Lab right now.
        </p>
        <div className="flex flex-wrap gap-3">
          <Link to="/auth" className="rt-btn-primary inline-flex min-h-11 items-center rounded-xl px-5 font-semibold no-underline">
            Sign in / Demo student
          </Link>
          <Link to="/visuals" className="inline-flex min-h-11 items-center rounded-xl border border-slate-600 px-4 text-sm text-slate-100 no-underline">
            Open 3D Visual Lab
          </Link>
        </div>
      </section>
    );
  }

  if (error || !dashboard) return <ErrorState message={error ?? "Unable to load student data."} />;

  const filteredTopics = topics.filter((t) => t.grade_level === gradeFilter);
  const filteredQuestions = questions.filter((q) => {
    if (q.grade_level !== gradeFilter) return false;
    if (topicFilter && q.topic_slug !== topicFilter) return false;
    return true;
  });

  async function handleAddGoal(e: React.FormEvent) {
    e.preventDefault();
    if (!goalLabel.trim()) return;
    setNotice(null);
    try {
      await studentApi.createGoal({ period: goalPeriod, target_count: goalTarget, label: goalLabel.trim() });
      setGoalLabel("");
      setProgress(await studentApi.progress());
      setNotice("Learning goal saved.");
    } catch (err: unknown) {
      setNotice(mapErrorMessage(err));
    }
  }

  async function handleRemoveGoal(id: number) {
    setNotice(null);
    try {
      await studentApi.deleteGoal(id);
      setProgress(await studentApi.progress());
      setNotice("Learning goal removed.");
    } catch (err: unknown) {
      setNotice(mapErrorMessage(err));
    }
  }

  async function handleInvitation(membershipId: number, action: "accept" | "decline") {
    setNotice(null);
    try {
      await studentApi.respondInvitation(membershipId, action);
      setNotice(action === "accept" ? "Class invitation accepted." : "Class invitation declined.");
      await loadAll();
    } catch (err: unknown) {
      setNotice(mapErrorMessage(err));
    }
  }

  async function handleJoinClass(e: React.FormEvent) {
    e.preventDefault();
    if (!joinCodeInput.trim()) return;
    setNotice(null);
    try {
      const joined = await studentApi.joinClass(joinCodeInput.trim());
      setJoinCodeInput("");
      setNotice(`Joined ${joined.class_name}.`);
      await loadAll();
    } catch (err: unknown) {
      setNotice(mapErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <section className="rt-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl sm:text-3xl font-bold text-white">
                Welcome back, {dashboard.welcome_name}
              </h1>
              {dashboard.is_demo ? <StatusBadge tone="amber">Synthetic Demo</StatusBadge> : null}
            </div>
            <p className="text-xs text-slate-400">{dashboard.summary.note}</p>
          </div>
          <a
            href="/api/v1/reports/student/me?format=csv"
            className="min-h-10 inline-flex items-center rounded-xl border border-teal-400/50 bg-teal-950/60 px-3.5 text-xs font-medium text-teal-100 no-underline"
          >
            Download CSV Report
          </a>
        </div>

        {notice ? (
          <p role="status" className="rounded-xl border border-teal-400/50 bg-teal-950/50 px-3.5 py-2 text-xs text-teal-100">
            {notice}
          </p>
        ) : null}

        <div role="tablist" aria-label="Student hub sections" className="flex flex-wrap gap-2">
          {(
            [
              ["overview", "Dashboard"],
              ["learn", "My Learning (Classes 5–8)"],
              ["progress", "My Progress & Goals"],
              ["journal", `Mistake Journal (${journal.length})`],
              ["history", "Learning History"],
            ] as [Tab, string][]
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={tab === k}
              onClick={() => setTab(k)}
              className={`min-h-10 rounded-xl border px-3.5 text-sm font-medium ${
                tab === k
                  ? "border-violet-400 bg-violet-600/30 text-white"
                  : "border-slate-700 bg-slate-900/70 text-slate-300 hover:text-white"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </section>

      {dashboard.growth && (tab === "overview" || tab === "progress") && (
        <PracticeTree growth={dashboard.growth} onPractice={() => setTab("learn")} />
      )}
      {tab === "overview" ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-4">
            {[
              { label: "Attempts", value: dashboard.summary.questions_attempted },
              { label: "Correct Answers", value: dashboard.summary.questions_correct },
              { label: "Exercises Completed", value: dashboard.summary.exercises_completed },
              { label: "Evidence Findings", value: dashboard.summary.evidence_findings_count },
            ].map((s) => (
              <div key={s.label} className="rt-card rounded-2xl p-4">
                <p className="text-xs text-slate-400">{s.label}</p>
                <p className="text-2xl font-bold text-white">{s.value}</p>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="rt-card lg:col-span-6 rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">Continue Learning</h2>
              {dashboard.continue_learning ? (
                <div className="rounded-xl border border-violet-500/30 bg-slate-900/70 p-4 space-y-3">
                  <div className="flex flex-wrap gap-2">
                    <StatusBadge tone="indigo">
                      Class {dashboard.continue_learning.grade_level} · {dashboard.continue_learning.topic_title}
                    </StatusBadge>
                    <StatusBadge tone="amber">Draft</StatusBadge>
                  </div>
                  <p className="font-medium text-white">{dashboard.continue_learning.stem}</p>
                  <div className="flex flex-wrap gap-2">
                    <Link
                      to={`/solve/${dashboard.continue_learning.question_code}`}
                      className="rt-btn-primary inline-flex min-h-10 items-center rounded-xl px-4 text-sm font-semibold no-underline"
                    >
                      Resume Question
                    </Link>
                    <Link
                      to={`/visuals?model=${dashboard.continue_learning.visual_model_key ?? "fractions"}`}
                      className="inline-flex min-h-10 items-center rounded-xl border border-teal-400/50 px-3 text-xs text-teal-100 no-underline"
                    >
                      Open Visual Model
                    </Link>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-300">Start your first question from My Learning!</p>
              )}

              <h3 className="text-sm font-semibold text-slate-200 pt-2">Class Invitations &amp; Join Code</h3>
              {invitations.length > 0 ? (
                <div className="space-y-2">
                  {invitations.map((inv) => (
                    <div key={inv.membership_id} className="rounded-xl border border-amber-400/40 bg-amber-950/30 p-3 text-xs space-y-2">
                      <p className="text-white font-semibold">{inv.class_name} (Class {inv.grade_level})</p>
                      <p className="text-slate-300">Invited by {inv.teacher_name}. Accepting lets this teacher view your practice attempts and redacted explanations.</p>
                      <div className="flex gap-2">
                        <button type="button" onClick={() => void handleInvitation(inv.membership_id, "accept")} className="min-h-8 rounded-lg bg-emerald-600 px-3 font-semibold text-white">Accept</button>
                        <button type="button" onClick={() => void handleInvitation(inv.membership_id, "decline")} className="min-h-8 rounded-lg border border-slate-600 px-3 text-slate-200">Decline</button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
              <form onSubmit={handleJoinClass} className="flex flex-wrap gap-2">
                <input
                  placeholder="Enter class join code (e.g. 6A-DEMO)"
                  value={joinCodeInput}
                  onChange={(e) => setJoinCodeInput(e.target.value)}
                  className="flex-1 min-h-9 rounded-lg border border-slate-700 bg-slate-900 px-3 text-xs text-white"
                />
                <button type="submit" className="min-h-9 rounded-lg border border-violet-400/50 bg-violet-950/50 px-3 text-xs font-medium text-violet-100">
                  Join Class
                </button>
              </form>

              <h3 className="text-sm font-semibold text-slate-200 pt-2">Class Assignments</h3>
              {dashboard.assignments.length === 0 ? (
                <p className="text-xs text-slate-400">No assignments yet.</p>
              ) : (
                dashboard.assignments.map((a) => (
                  <div key={a.id} className="rounded-xl border border-slate-700/80 bg-slate-900/60 p-3 space-y-2 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{a.title}</span>
                      <StatusBadge tone="indigo">{a.completed_count}/{a.total_count} tried</StatusBadge>
                    </div>
                    <p className="text-slate-400">{a.instructions}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {a.question_codes.map((qc) => (
                        <Link
                          key={qc}
                          to={`/solve/${qc}?assignmentId=${a.id}`}
                          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-violet-200 no-underline hover:border-violet-400"
                        >
                          {qc}
                        </Link>
                      ))}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="rt-card lg:col-span-6 rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-semibold text-white">Recommended Next Steps</h2>
              <p className="text-xs text-slate-400">Generated by transparent rules from your attempts.</p>
              <div className="space-y-2.5">
                {dashboard.recommendations.map((rec, idx) => (
                  <div key={idx} className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-3.5 space-y-2">
                    <p className="text-sm font-semibold text-white">{rec.title}</p>
                    <p className="text-xs text-slate-300">{rec.reason}</p>
                    <div className="flex flex-wrap gap-2 text-xs">
                      {rec.visual_model_key ? (
                        <Link
                          to={`/visuals?model=${rec.visual_model_key}`}
                          className="rounded-lg border border-teal-400/50 bg-teal-950/60 px-2.5 py-1 text-teal-100 no-underline"
                        >
                          Visual Explorer
                        </Link>
                      ) : null}
                      {rec.topic_slug ? (
                        <button
                          type="button"
                          onClick={() => {
                            const t = topics.find((item) => item.slug === rec.topic_slug);
                            if (t) setGradeFilter(t.grade_level);
                            setTopicFilter(rec.topic_slug ?? "");
                            setTab("learn");
                          }}
                          className="rounded-lg border border-violet-400/50 bg-violet-950/60 px-2.5 py-1 text-violet-100"
                        >
                          Open Topic
                        </button>
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>

              <h3 className="text-sm font-semibold text-slate-200 pt-2">Milestones &amp; Badges</h3>
              <div className="flex flex-wrap gap-2">
                {dashboard.badges.map((b) => (
                  <span
                    key={b.badge_code}
                    title={b.description}
                    className="rounded-full border border-teal-400/50 bg-teal-950/60 px-3 py-1 text-xs font-medium text-teal-100"
                  >
                    {b.title}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {tab === "learn" ? (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            {[5, 6, 7, 8].map((g) => (
              <button
                key={g}
                type="button"
                onClick={() => {
                  setGradeFilter(g);
                  setTopicFilter("");
                }}
                className={`min-h-10 rounded-xl border px-4 text-sm font-medium ${gradeFilter === g ? "border-violet-400 bg-violet-600/30 text-white" : "border-slate-700 bg-slate-900 text-slate-300"}`}
              >
                Class {g}
              </button>
            ))}
            <span className="text-xs text-slate-400 ml-2">
              Initial draft topic map — awaiting educator curriculum review.
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {filteredTopics.map((t) => (
              <button
                key={t.slug}
                type="button"
                onClick={() => setTopicFilter(topicFilter === t.slug ? "" : t.slug)}
                className={`rt-card rounded-2xl p-4 text-left space-y-2 transition-colors ${topicFilter === t.slug ? "border-teal-400" : ""}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-white">{t.title}</span>
                  <StatusBadge tone="indigo">{t.question_count} Qs</StatusBadge>
                </div>
                <p className="text-xs text-slate-300">{t.description}</p>
              </button>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {filteredQuestions.map((q) => (
              <div key={q.code} className="rt-card rounded-2xl p-4 space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge tone="indigo">{q.code}</StatusBadge>
                  <StatusBadge tone="amber">{q.difficulty}</StatusBadge>
                  <span className="text-xs text-slate-400">{q.topic_title}</span>
                </div>
                <p className="font-medium text-white">{q.stem}</p>
                <div className="flex flex-wrap gap-2">
                  <Link
                    to={`/solve/${q.code}`}
                    className="rt-btn-primary inline-flex min-h-10 items-center rounded-xl px-4 text-xs font-semibold no-underline"
                  >
                    Solve &amp; Explain
                  </Link>
                  {q.visual_model_key ? (
                    <Link
                      to={`/visuals?model=${q.visual_model_key}`}
                      className="inline-flex min-h-10 items-center rounded-xl border border-teal-400/50 px-3 text-xs text-teal-100 no-underline"
                    >
                      Visual Lab
                    </Link>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {tab === "progress" && progress ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <section className="rt-card lg:col-span-7 rounded-2xl p-5 space-y-4">
            <h2 className="text-lg font-semibold text-white">Topic-Wise Practice Activity</h2>
            <p className="text-xs text-slate-400">{progress.disclaimer}</p>
            <div className="space-y-3">
              {progress.topics.map((tp) => (
                <div key={tp.topic_id} className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-200">
                    <span>
                      Class {tp.grade_level} · {tp.topic_title}
                    </span>
                    <span>
                      {tp.questions_correct}/{tp.questions_attempted} correct · {tp.exercises_completed} exercises
                    </span>
                  </div>
                  <div className="h-3 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-violet-500 to-teal-400"
                      style={{
                        width: `${tp.questions_attempted ? (tp.questions_correct / tp.questions_attempted) * 100 : 0}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
              {progress.topics.length === 0 ? (
                <p className="text-sm text-slate-400">Complete a question to see topic activity.</p>
              ) : null}
            </div>
          </section>

          <section className="rt-card lg:col-span-5 rounded-2xl p-5 space-y-4">
            <h2 className="text-lg font-semibold text-white">Daily &amp; Weekly Learning Goals</h2>
            <div className="space-y-2.5">
              {progress.goals.map((g) => (
                <div key={g.id} className="rounded-xl border border-slate-700 bg-slate-900/75 p-3 space-y-1.5">
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-white">{g.label}</span>
                    <button
                      type="button"
                      onClick={() => void handleRemoveGoal(g.id)}
                      className="text-slate-400 hover:text-rose-300"
                    >
                      Remove
                    </button>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-teal-400"
                      style={{ width: `${Math.min(100, (g.current_count / g.target_count) * 100)}%` }}
                    />
                  </div>
                  <p className="text-xs text-slate-400">
                    {g.current_count} / {g.target_count} ({g.period})
                  </p>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddGoal} className="space-y-2 pt-2 border-t border-slate-800">
              <p className="text-xs font-semibold text-slate-300">Add a goal</p>
              <input
                required
                placeholder="e.g. Practise 2 fraction comparisons"
                value={goalLabel}
                onChange={(e) => setGoalLabel(e.target.value)}
                className="w-full min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-3 text-xs text-white"
              />
              <div className="flex gap-2">
                <select
                  value={goalPeriod}
                  onChange={(e) => setGoalPeriod(e.target.value as "daily" | "weekly")}
                  className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2 text-xs text-white"
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                </select>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={goalTarget}
                  onChange={(e) => setGoalTarget(Number(e.target.value))}
                  className="w-20 min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2 text-xs text-white"
                />
                <button type="submit" className="min-h-10 rounded-lg bg-violet-600 px-3 text-xs font-semibold text-white">
                  Save
                </button>
              </div>
            </form>
          </section>
        </div>
      ) : null}

      {tab === "journal" ? (
        <div className="space-y-4">
          {journal.length === 0 ? (
            <div className="rt-card rounded-2xl p-6 text-sm text-slate-300">
              Your Mistake Journal is empty. Any incorrect attempt or explanation-supported finding will appear here for review.
            </div>
          ) : (
            journal.map((entry) => (
              <div key={entry.attempt_id} className="rt-card rounded-2xl p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge tone="indigo">{entry.question_code}</StatusBadge>
                    <StatusBadge tone="amber">{entry.outcome.replace(/_/g, " ")}</StatusBadge>
                  </div>
                  <span className="text-xs text-slate-400">{new Date(entry.created_at).toLocaleDateString()}</span>
                </div>
                <p className="font-semibold text-white">{entry.stem}</p>
                <p className="text-xs text-slate-300">
                  Your submitted explanation:{" "}
                  {entry.redacted_explanation ? (
                    <span className="italic text-slate-100">"{entry.redacted_explanation}"</span>
                  ) : (
                    <span className="text-slate-400">No written explanation was provided.</span>
                  )}
                </p>
                {entry.evidence.map((ev, i) => (
                  <div key={i} className="rounded-xl border border-violet-500/30 bg-violet-950/30 p-3 text-xs space-y-1">
                    <p className="font-semibold text-violet-200">{ev.name}</p>
                    <p className="text-slate-200">
                      Quoted evidence: <mark className="rounded bg-amber-500/30 px-1 text-amber-100">{ev.quote}</mark>
                    </p>
                  </div>
                ))}
                <p className="text-xs text-teal-200">
                  Suggested solution: {entry.solution_explanation}
                </p>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/solve/${entry.question_code}`} className="min-h-9 inline-flex items-center rounded-lg border border-violet-400/50 px-3 text-xs text-violet-100 no-underline">
                    Retry question
                  </Link>
                  {entry.visual_model_key ? (
                    <Link to={`/visuals?model=${entry.visual_model_key}`} className="min-h-9 inline-flex items-center rounded-lg border border-teal-400/50 px-3 text-xs text-teal-100 no-underline">
                      Explore visual model
                    </Link>
                  ) : null}
                </div>
              </div>
            ))
          )}
        </div>
      ) : null}

      {tab === "history" && history ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rt-card rounded-2xl p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Question Attempts</h2>
            <div className="space-y-2">
              {history.question_attempts.map((a) => (
                <div key={a.id} className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">
                      {a.question_code} · Attempt #{a.id}
                    </span>
                    <StatusBadge
                      tone={
                        a.outcome === "safety_stop" || a.is_correct === null
                          ? "slate"
                          : a.is_correct
                            ? "green"
                            : "amber"
                      }
                    >
                      {a.outcome === "safety_stop" || a.is_correct === null
                        ? "Support shown"
                        : a.is_correct
                          ? "Correct"
                          : "Not quite"}
                    </StatusBadge>
                  </div>
                  <p className="text-slate-300">{a.stem}</p>
                  {a.outcome === "safety_stop" ? null : (
                    <p className="text-slate-300">
                      Your submitted explanation:{" "}
                      {a.redacted_explanation ? (
                        <span className="italic text-slate-100">"{a.redacted_explanation}"</span>
                      ) : (
                        <span className="text-slate-400">No written explanation was provided.</span>
                      )}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="rt-card rounded-2xl p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Practice Exercise Attempts</h2>
            <div className="space-y-2">
              {history.exercise_attempts.map((ea) => (
                <div key={ea.id} className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-3 text-xs flex items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-white">{ea.exercise_title}</p>
                    <p className="text-slate-400">{ea.exercise_code} · Attempt {ea.attempt_number}</p>
                  </div>
                  <StatusBadge tone={ea.is_correct ? "green" : "amber"}>
                    {ea.is_correct ? "Completed" : "Hint shown"}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}
