import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ErrorState, LoadingState } from "../components/FeedbackStates";
import { StatusBadge } from "../components/StatusBadge";
import { mapErrorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";
import { catalogApi, type ConceptMapData } from "../lib/platformApi";

export function ConceptMapPage() {
  const { user } = useAuth();
  const [data, setData] = useState<ConceptMapData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCode, setSelectedCode] = useState<string | null>("F2");
  const [viewMode, setViewMode] = useState<"graph" | "list">("graph");
  const [rationale, setRationale] = useState("");
  const [reviewMsg, setReviewMsg] = useState<string | null>(null);

  async function loadMap() {
    setLoading(true);
    setError(null);
    try {
      const res = await catalogApi.concepts();
      setData(res);
    } catch (err: unknown) {
      setError(mapErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadMap();
  }, []);

  if (loading) return <LoadingState message="Loading concept map..." />;
  if (error || !data) {
    return (
      <div className="space-y-3">
        <ErrorState message={error ?? "Could not load concept map."} />
        <button
          type="button"
          onClick={() => void loadMap()}
          className="min-h-10 rounded-xl border border-violet-400/50 bg-slate-900 px-4 text-sm text-violet-100"
        >
          Retry
        </button>
      </div>
    );
  }

  if (data.nodes.length === 0) {
    return (
      <section className="rt-card rounded-2xl p-6 space-y-3">
        <h1 className="text-2xl font-bold text-white">Concept Map &amp; Learning Paths</h1>
        <p className="text-sm text-slate-300">No concepts are currently loaded in the catalogue.</p>
      </section>
    );
  }

  const grades = [5, 6, 7, 8];
  const coords: Record<string, { x: number; y: number }> = {};
  grades.forEach((g, colIdx) => {
    const group = data.nodes.filter((n) => n.grade_level === g);
    group.forEach((n, rowIdx) => {
      coords[n.code] = { x: 110 + colIdx * 230, y: 70 + rowIdx * 92 };
    });
  });

  const selectedNode = data.nodes.find((n) => n.code === selectedCode) ?? data.nodes[0];
  const relatedEdges = selectedNode
    ? data.edges.filter((e) => e.from_code === selectedNode.code || e.to_code === selectedNode.code)
    : [];
  const maxHeight = Math.max(
    460,
    ...grades.map((g) => data.nodes.filter((n) => n.grade_level === g).length * 98 + 80)
  );

  async function handleEdgeReview(edgeId: number, action: "approve" | "reject") {
    if (rationale.trim().length < 8) {
      setReviewMsg("Enter a short review rationale (at least 8 characters) before submitting.");
      return;
    }
    setReviewMsg(null);
    try {
      const updated = await catalogApi.reviewEdge(edgeId, {
        action,
        reviewer_name: user?.display_name ?? "",
        rationale: rationale.trim(),
      });
      setRationale("");
      setReviewMsg(
        updated.status === "approved"
          ? "Edge approved by two distinct authenticated reviewers."
          : `Review recorded (status: ${updated.status}; two distinct authenticated reviewers required for approval).`
      );
      await loadMap();
    } catch (err: unknown) {
      setReviewMsg(mapErrorMessage(err));
    }
  }

  const canReview = user && (user.role === "teacher" || user.role === "admin");
  const approvedEdgeCount = data.edges.filter((e) => e.status === "approved").length;
  const draftEdgeCount = data.edges.filter((e) => e.status === "draft").length;

  return (
    <div className="space-y-6">
      <section className="rt-card rounded-2xl p-6 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Concept Map &amp; Learning Paths</h1>
          <div className="flex flex-wrap gap-2">
            <StatusBadge tone="amber">Dashed = Draft ({draftEdgeCount})</StatusBadge>
            <StatusBadge tone="green">Solid = Approved ({approvedEdgeCount})</StatusBadge>
            <button
              type="button"
              onClick={() => setViewMode((m) => (m === "graph" ? "list" : "graph"))}
              className="min-h-8 rounded-lg border border-slate-600 bg-slate-900 px-3 text-xs font-medium text-slate-100 hover:border-violet-400"
            >
              {viewMode === "graph" ? "List view (accessible)" : "Graph view"}
            </button>
          </div>
        </div>
        <p className="text-sm text-slate-300">
          Prerequisite traces only traverse edges approved by two distinct authenticated human reviewers. Draft edges are shown for planning only and are never presented as approved pathways.
        </p>
      </section>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rt-card lg:col-span-8 rounded-2xl p-4 overflow-x-auto">
          {viewMode === "list" ? (
            <div className="grid gap-4 sm:grid-cols-2" aria-label="Concept list by grade">
              {grades.map((g) => (
                <div key={g} className="space-y-2">
                  <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    Class {g}
                  </h2>
                  {data.nodes
                    .filter((n) => n.grade_level === g)
                    .map((n) => (
                      <button
                        key={n.code}
                        type="button"
                        onClick={() => setSelectedCode(n.code)}
                        className={`w-full rounded-xl border p-3 text-left text-xs transition-colors ${
                          selectedNode?.code === n.code
                            ? "border-violet-400 bg-violet-950/60 text-white"
                            : "border-slate-700 bg-slate-900/70 text-slate-200 hover:border-violet-400/60"
                        }`}
                      >
                        <span className="font-bold text-violet-300">{n.code}</span> — {n.name}
                      </button>
                    ))}
                </div>
              ))}
            </div>
          ) : (
            <svg
              viewBox={`0 0 940 ${maxHeight}`}
              className="w-full min-w-[740px]"
              role="group"
              aria-label="Prerequisite concept map across Classes 5 to 8"
            >
            {grades.map((g, colIdx) => (
              <text key={g} x={110 + colIdx * 230} y={28} fill="#94a3b8" textAnchor="middle" fontSize="13" fontWeight="bold">
                Class {g}
              </text>
            ))}

            {data.edges.map((e) => {
              const a = coords[e.from_code];
              const b = coords[e.to_code];
              if (!a || !b) return null;
              const stroke =
                e.status === "approved"
                  ? "#10b981"
                  : e.status === "rejected"
                    ? "#64748b"
                    : "#f59e0b";
              const isHighlighted =
                selectedNode && (e.from_code === selectedNode.code || e.to_code === selectedNode.code);
              return (
                <line
                  key={e.id}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={stroke}
                  strokeWidth={isHighlighted ? 3 : 1.75}
                  strokeDasharray={e.status === "draft" ? "6 4" : undefined}
                  opacity={isHighlighted ? 1 : 0.45}
                />
              );
            })}

            {data.nodes.map((n) => {
              const p = coords[n.code];
              if (!p) return null;
              const isSel = selectedNode?.code === n.code;
              return (
                <g
                  key={n.code}
                  onClick={() => setSelectedCode(n.code)}
                  className="cursor-pointer"
                  role="button"
                  tabIndex={0}
                  onKeyDown={(ev) => {
                    if (ev.key === "Enter" || ev.key === " ") {
                      ev.preventDefault();
                      setSelectedCode(n.code);
                    }
                  }}
                >
                  <rect
                    x={p.x - 102}
                    y={p.y - 26}
                    width={204}
                    height={52}
                    rx={12}
                    fill={isSel ? "#312e81" : "#0f172a"}
                    stroke={isSel ? "#a78bfa" : "#334155"}
                    strokeWidth={isSel ? 2.5 : 1.5}
                  />
                  <text x={p.x} y={p.y - 6} fill="#c4b5fd" textAnchor="middle" fontSize="11" fontWeight="bold">
                    {n.code}
                  </text>
                  <text x={p.x} y={p.y + 12} fill="#f8fafc" textAnchor="middle" fontSize="9.2">
                    {n.name}
                  </text>
                </g>
              );
            })}
            </svg>
          )}
        </div>

        <aside className="rt-card lg:col-span-4 rounded-2xl p-5 space-y-4">
          {selectedNode ? (
            <>
              <div className="space-y-1">
                <StatusBadge tone="indigo">{selectedNode.code} · Class {selectedNode.grade_level}</StatusBadge>
                <h2 className="text-lg font-bold text-white">{selectedNode.name}</h2>
              </div>

              <div className="flex flex-wrap gap-2">
                <Link
                  to={`/visuals?model=${selectedNode.visual_model_key ?? "fractions"}`}
                  className="min-h-10 inline-flex items-center rounded-xl border border-teal-400/50 bg-teal-950/60 px-3 text-xs font-medium text-teal-100 no-underline"
                >
                  Open visual model
                </Link>
              </div>

              {selectedNode.question_codes.length > 0 ? (
                <div className="space-y-1.5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    Linked Questions
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedNode.question_codes.map((qc) => (
                      <Link
                        key={qc}
                        to={`/solve/${qc}`}
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-violet-200 hover:border-violet-400 no-underline"
                      >
                        {qc}
                      </Link>
                    ))}
                  </div>
                </div>
              ) : null}

              <div className="space-y-2.5">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Connected Prerequisite Edges
                </p>
                {canReview ? (
                  <div className="space-y-1.5">
                    <p className="text-xs text-slate-300">
                      Signed in as reviewer: <strong className="text-white">{user.display_name}</strong>
                    </p>
                    <textarea
                      rows={2}
                      placeholder="Review rationale (required, min 8 characters)"
                      value={rationale}
                      onChange={(e) => setRationale(e.target.value)}
                      className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                    />
                  </div>
                ) : null}
                {reviewMsg ? <p role="status" className="text-xs text-teal-200">{reviewMsg}</p> : null}
                {relatedEdges.length === 0 ? (
                  <p className="text-xs text-slate-400">No prerequisite edges connected to this concept yet.</p>
                ) : null}
                {relatedEdges.map((edge) => (
                  <div key={edge.id} className="rounded-xl border border-slate-700/80 bg-slate-900/75 p-3 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">
                        {edge.from_code} → {edge.to_code}
                      </span>
                      <StatusBadge tone={edge.status === "approved" ? "green" : edge.status === "rejected" ? "red" : "amber"}>
                        {edge.status}
                      </StatusBadge>
                    </div>
                    <p className="text-slate-400">{edge.rationale}</p>
                    <p className="text-slate-400">
                      Reviewers: {[edge.reviewer_1, edge.reviewer_2].filter(Boolean).join(", ") || "None yet"}
                    </p>
                    {canReview ? (
                      <div className="flex gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => void handleEdgeReview(edge.id, "approve")}
                          className="min-h-8 rounded-lg border border-emerald-500/50 bg-emerald-950/60 px-2.5 text-emerald-100"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleEdgeReview(edge.id, "reject")}
                          className="min-h-8 rounded-lg border border-rose-500/50 bg-rose-950/60 px-2.5 text-rose-100"
                        >
                          Reject
                        </button>
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            </>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
