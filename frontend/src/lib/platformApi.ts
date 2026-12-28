import { ApiClientError } from "./api";
import type { ApiErrorEnvelope } from "./types";

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)rt_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function platformFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? "GET").toUpperCase();
  const isUnsafe = method === "POST" || method === "PUT" || method === "PATCH" || method === "DELETE";
  const csrf = isUnsafe ? getCsrfToken() : null;
  const resp = await fetch(url, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!resp.ok) {
    let code = "internal_error";
    let message = `Request failed (${resp.status})`;
    try {
      const body = (await resp.json()) as Partial<ApiErrorEnvelope>;
      if (body.error?.code) code = body.error.code;
      if (body.error?.message) message = body.error.message;
    } catch {
      // keep fallback
    }
    throw new ApiClientError(resp.status, code, message);
  }
  return (await resp.json()) as T;
}

export interface PlatformUser {
  id: number;
  email: string;
  display_name: string;
  role: "student" | "teacher" | "admin";
  preferred_language: "en" | "hi" | "mr";
  is_demo: boolean;
  grade_level: number | null;
  consent_status: string | null;
  school_name: string | null;
}

export interface DemoAccountInfo {
  role: string;
  label: string;
  email: string;
}

export interface TopicItem {
  id: number;
  slug: string;
  title: string;
  grade_level: number;
  description: string;
  curriculum_status: string;
  visual_model_key: string | null;
  question_count: number;
}

export interface CatalogQuestionSummary {
  code: string;
  stem: string;
  grade_level: number;
  topic_slug: string;
  topic_title: string;
  difficulty: "easy" | "medium" | "hard";
  question_type: "mcq" | "numeric";
  visual_model_key: string | null;
  status: string;
  source: string;
}

export interface CatalogQuestionDetail {
  code: string;
  stem: string;
  grade_level: number;
  topic_slug: string;
  topic_title: string;
  concept_code: string | null;
  concept_name: string | null;
  difficulty: "easy" | "medium" | "hard";
  question_type: "mcq" | "numeric";
  hint: string;
  visual_model_key: string | null;
  visual_config: Record<string, unknown> | null;
  status: string;
  source: string;
  options: { key: string; label: string; visual_config?: Record<string, unknown> | null }[];
  reasoning_options: { id: string; label: string }[];
  related_question_codes: string[];
}

export interface CatalogDiagnosisResult {
  persisted: boolean;
  diagnosis_result_id: number | null;
  question_code: string;
  selected_option_key: string | null;
  correct_option_key: string | null;
  correct_answer_label: string;
  is_correct: boolean | null;
  outcome: string;
  confidence_label: string;
  is_partially_correct: boolean;
  explanation: {
    status: "not_provided" | "analysed" | "not_analysed_language" | "safety_stop";
    text: string | null;
    redactions: string[];
    highlights: { start: number; end: number; misconception_id: string; source: "rule" | "verifier" }[];
  };
  findings: {
    misconception_code: string;
    name: string;
    student_message: string;
    source: "rule" | "verifier";
    quote: string;
    span: { start: number; end: number };
    strength: string;
    suspected_gap_code: string;
    recommended_exercise_code: string | null;
    recommended_visual_key: string | null;
  }[];
  pattern_checks: { misconception_id: string; name: string; message: string }[];
  not_confirmed: { misconception_id: string; reason: string }[];
  notices: string[];
  trace: { status: string; message: string; steps: { concept_id: string; name: string }[] };
  recommended_concept_code: string | null;
  recommended_exercise_code: string | null;
  recommended_visual_key: string | null;
  solution_explanation: string | null;
  expected_reasoning: string | null;
  summary_message: string;
  safety_message: string | null;
  mode: string;
  badges_earned: { badge_code: string; title: string; description: string }[];
}

export interface LatestAttemptData {
  attempt_id: number;
  diagnosis_result_id: number | null;
  question_code: string;
  selected_option_key: string | null;
  correct_answer_label?: string;
  is_correct: boolean | null;
  outcome: string;
  confidence_label: string;
  explanation: {
    status: "not_provided" | "analysed" | "not_analysed_language" | "safety_stop";
    text: string | null;
    redactions: string[];
  };
  findings: {
    misconception_code: string;
    name: string;
    quote: string;
    source: string;
    strength: string;
  }[];
  pattern_checks: { misconception_id: string; name: string; message: string }[];
  solution_explanation: string | null;
  expected_reasoning: string | null;
  summary_message: string;
  created_at: string;
}

export interface CatalogExerciseView {
  code: string;
  title: string;
  prompt: string;
  visual_model_key: string | null;
  options: { id: string; label: string }[];
  status: string;
}

export interface StudentDashboardData {
  growth?: { days: number; streak: number; best: number; today: boolean };
  welcome_name: string;
  is_demo: boolean;
  summary: {
    questions_attempted: number;
    questions_correct: number;
    exercises_completed: number;
    evidence_findings_count: number;
    note: string;
  };
  continue_learning: {
    question_code: string;
    stem: string;
    topic_slug: string;
    topic_title: string;
    grade_level: number;
    visual_model_key: string | null;
  } | null;
  assignments: {
    id: number;
    title: string;
    instructions: string;
    class_name: string;
    question_codes: string[];
    completed_count: number;
    total_count: number;
    due_at: string | null;
  }[];
  recommendations: {
    kind: string;
    title: string;
    reason: string;
    misconception_code?: string;
    concept_code?: string;
    exercise_code?: string | null;
    topic_slug?: string;
    visual_model_key?: string | null;
  }[];
  recent_attempts: {
    id: number;
    question_code: string;
    stem: string;
    is_correct: boolean | null;
    outcome: string;
    confidence_label: string;
    created_at: string;
  }[];
  badges: { badge_code: string; title: string; description: string; earned_at: string }[];
}

export interface StudentProgressData {
  topics: {
    topic_id: number;
    topic_slug: string;
    topic_title: string;
    grade_level: number;
    questions_attempted: number;
    questions_correct: number;
    exercises_completed: number;
    evidence_findings_count: number;
    last_attempt_at: string | null;
  }[];
  goals: { id: number; period: string; label: string; target_count: number; current_count: number }[];
  badges: { badge_code: string; title: string; description: string; earned_at: string }[];
  disclaimer: string;
}

export interface JournalEntry {
  attempt_id: number;
  question_code: string;
  stem: string;
  selected_option_key: string | null;
  is_correct: boolean | null;
  outcome: string;
  confidence_label: string;
  redacted_explanation: string | null;
  solution_explanation: string;
  visual_model_key: string | null;
  recommended_exercise_code: string | null;
  summary_message: string;
  evidence: { misconception_code: string; name: string; quote: string; source: string; strength: string }[];
  created_at: string;
}

export interface ConceptMapData {
  nodes: {
    id: number;
    code: string;
    name: string;
    grade_level: number;
    topic_slug: string | null;
    visual_model_key: string | null;
    status: string;
    question_codes: string[];
  }[];
  edges: {
    id: number;
    from_code: string;
    to_code: string;
    rationale: string;
    status: "draft" | "approved" | "rejected";
    reviewer_1: string | null;
    reviewer_2: string | null;
    reviewed_on: string | null;
  }[];
}

export interface TeacherOverviewData {
  teacher_name: string;
  is_demo: boolean;
  counts: {
    classes: number;
    students: number;
    attempts: number;
    evidence_supported_findings: number;
    tentative_patterns: number;
    assignments: number;
  };
  classes: {
    id: number;
    name: string;
    grade_level: number;
    join_code: string;
    is_demo: boolean;
    student_count: number;
  }[];
  recent_assignments: {
    id: number;
    class_id: number;
    title: string;
    difficulty: string;
    question_count: number;
    due_at: string | null;
  }[];
}

export const authApi = {
  demoAccounts: () => platformFetch<DemoAccountInfo[]>("/api/v1/auth/demo-accounts"),
  me: () => platformFetch<PlatformUser>("/api/v1/auth/me"),
  login: (email: string, password: string) =>
    platformFetch<{ token: string; user: PlatformUser }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: {
    email: string;
    password: string;
    display_name: string;
    role: "student" | "teacher";
    grade_level?: number;
    join_code?: string;
    invite_code?: string;
    school_name?: string;
    preferred_language?: "en" | "hi" | "mr";
  }) =>
    platformFetch<{ token: string; user: PlatformUser }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  logout: () => platformFetch<{ ok: boolean }>("/api/v1/auth/logout", { method: "POST" }),
  updatePreferences: (payload: {
    display_name?: string;
    preferred_language?: "en" | "hi" | "mr";
    grade_level?: number;
  }) =>
    platformFetch<PlatformUser>("/api/v1/auth/preferences", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
};

export const catalogApi = {
  topics: (grade?: number) =>
    platformFetch<TopicItem[]>(`/api/v1/catalog/topics${grade ? `?grade=${grade}` : ""}`),
  questions: (params?: { grade?: number; topic?: string; difficulty?: string }) => {
    const qs = new URLSearchParams();
    if (params?.grade) qs.set("grade", String(params.grade));
    if (params?.topic) qs.set("topic", params.topic);
    if (params?.difficulty) qs.set("difficulty", params.difficulty);
    const tail = qs.toString() ? `?${qs.toString()}` : "";
    return platformFetch<CatalogQuestionSummary[]>(`/api/v1/catalog/questions${tail}`);
  },
  question: (code: string) =>
    platformFetch<CatalogQuestionDetail>(`/api/v1/catalog/questions/${encodeURIComponent(code)}`),
  latestAttempt: (code: string) =>
    platformFetch<LatestAttemptData | null>(
      `/api/v1/catalog/questions/${encodeURIComponent(code)}/latest-attempt`
    ),
  submitAttempt: (
    code: string,
    payload: {
      selected_option_key?: string | null;
      submitted_value?: string | null;
      explanation?: string | null;
      reasoning_option_id?: string | null;
      input_mode?: "none" | "option" | "text" | "voice_transcript";
      assignment_id?: number | null;
    }
  ) =>
    platformFetch<CatalogDiagnosisResult>(
      `/api/v1/catalog/questions/${encodeURIComponent(code)}/attempt`,
      { method: "POST", body: JSON.stringify(payload) }
    ),
  exercise: (code: string) =>
    platformFetch<CatalogExerciseView>(`/api/v1/catalog/exercises/${encodeURIComponent(code)}`),
  submitExercise: (
    code: string,
    payload: { option_key: string; attempt: 1 | 2; diagnosis_result_id?: number | null }
  ) =>
    platformFetch<{
      correct: boolean;
      hint: string | null;
      explanation: string | null;
      correct_option_key: string | null;
    }>(`/api/v1/catalog/exercises/${encodeURIComponent(code)}/attempt`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  concepts: () => platformFetch<ConceptMapData>("/api/v1/catalog/concepts"),
  reviewEdge: (
    edgeId: number,
    payload: { action: "comment_only" | "approve" | "reject"; reviewer_name: string; rationale?: string }
  ) =>
    platformFetch<{
      id: number;
      status: string;
      rationale: string;
      reviewer_1: string | null;
      reviewer_2: string | null;
      reviewed_on: string | null;
    }>(`/api/v1/catalog/concepts/edges/${edgeId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

export const studentApi = {
  dashboard: () => platformFetch<StudentDashboardData>("/api/v1/student/dashboard"),
  progress: () => platformFetch<StudentProgressData>("/api/v1/student/progress"),
  journal: () => platformFetch<JournalEntry[]>("/api/v1/student/journal"),
  history: () =>
    platformFetch<{
      question_attempts: {
        id: number;
        question_code: string;
        stem: string;
        selected_option_key: string | null;
        is_correct: boolean | null;
        outcome: string;
        redacted_explanation: string | null;
        summary_message: string;
        created_at: string;
      }[];
      exercise_attempts: {
        id: number;
        exercise_code: string;
        exercise_title: string;
        attempt_number: number;
        is_correct: boolean;
        created_at: string;
      }[];
    }>("/api/v1/student/history"),
  createGoal: (payload: { period: "daily" | "weekly"; target_count: number; label: string }) =>
    platformFetch("/api/v1/student/goals", { method: "POST", body: JSON.stringify(payload) }),
  deleteGoal: (id: number) =>
    platformFetch<{ ok: boolean }>(`/api/v1/student/goals/${id}`, { method: "DELETE" }),
  invitations: () =>
    platformFetch<
      {
        membership_id: number;
        class_id: number;
        class_name: string;
        grade_level: number;
        teacher_name: string;
        status: string;
        invited_at: string;
      }[]
    >("/api/v1/student/invitations"),
  respondInvitation: (membershipId: number, action: "accept" | "decline") =>
    platformFetch<{ membership_id: number; class_id: number; status: string }>(
      `/api/v1/student/invitations/${membershipId}/respond`,
      { method: "POST", body: JSON.stringify({ action }) }
    ),
  joinClass: (joinCode: string) =>
    platformFetch<{ class_id: number; class_name: string; grade_level: number; status: string }>(
      "/api/v1/student/classes/join",
      { method: "POST", body: JSON.stringify({ join_code: joinCode }) }
    ),
};

export const teacherApi = {
  overview: () => platformFetch<TeacherOverviewData>("/api/v1/teacher/overview"),
  classes: () =>
    platformFetch<
      {
        id: number;
        name: string;
        grade_level: number;
        join_code: string;
        academic_year: string;
        description: string;
        is_demo: boolean;
        student_count: number;
      }[]
    >("/api/v1/teacher/classes"),
  createClass: (payload: { name: string; grade_level: number; description?: string }) =>
    platformFetch<{ id: number; name: string; join_code: string }>("/api/v1/teacher/classes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  classStudents: (classId: number) =>
    platformFetch<
      {
        id: number;
        display_name: string;
        email: string;
        is_demo: boolean;
        questions_attempted: number;
        questions_correct: number;
        exercises_completed: number;
        evidence_findings: number;
      }[]
    >(`/api/v1/teacher/classes/${classId}/students`),
  addStudent: (classId: number, email: string) =>
    platformFetch<{ class_id: number; student_id: number; display_name: string; status: string; note: string }>(
      `/api/v1/teacher/classes/${classId}/students`,
      {
        method: "POST",
        body: JSON.stringify({ email }),
      }
    ),
  classInvitations: (classId: number) =>
    platformFetch<
      {
        membership_id: number;
        student_id: number;
        display_name: string;
        email: string;
        status: string;
        invited_at: string;
      }[]
    >(`/api/v1/teacher/classes/${classId}/invitations`),
  removeStudent: (classId: number, studentId: number) =>
    platformFetch(`/api/v1/teacher/classes/${classId}/students/${studentId}`, {
      method: "DELETE",
    }),
  insights: (classId?: number) =>
    platformFetch<{
      disclaimer: string;
      evidence_supported_patterns: { misconception_code: string; name: string; count: number; status: string }[];
      tentative_patterns: { misconception_code: string; name: string; count: number; status: string }[];
      topics_needing_revision: {
        topic_id: number;
        topic_title: string;
        grade_level: number;
        attempts: number;
        incorrect_attempts: number;
      }[];
    }>(`/api/v1/teacher/insights${classId ? `?class_id=${classId}` : ""}`),
  assignments: () =>
    platformFetch<
      {
        id: number;
        class_id: number;
        class_name: string;
        title: string;
        instructions: string;
        difficulty: string;
        question_codes: string[];
        due_at: string | null;
      }[]
    >("/api/v1/teacher/assignments"),
  createAssignment: (payload: {
    class_id: number;
    title: string;
    instructions?: string;
    difficulty: "easy" | "medium" | "hard";
    question_codes: string[];
  }) =>
    platformFetch("/api/v1/teacher/assignments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  reviews: () =>
    platformFetch<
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
        evidence: { id: number; misconception_code: string; quote: string; source: string }[];
        feedback: { id: number; verdict: string; comment: string; created_at: string }[];
      }[]
    >("/api/v1/teacher/reviews"),
  submitReview: (payload: {
    diagnosis_result_id: number;
    evidence_record_id?: number | null;
    verdict: "useful" | "incorrect" | "needs_review" | "flag_relationship";
    comment: string;
  }) =>
    platformFetch("/api/v1/teacher/reviews", { method: "POST", body: JSON.stringify(payload) }),
  generateQuestion: (payload: {
    topic_kind: "equivalent_fraction" | "percent_of" | "linear_equation" | "cuboid_volume";
    grade_level: number;
    difficulty: "easy" | "medium" | "hard";
    seed: number;
  }) =>
    platformFetch<{
      topic_slug: string;
      grade_level: number;
      difficulty: "easy" | "medium" | "hard";
      stem: string;
      check_expr: string;
      options: Record<string, unknown>[];
      hint: string;
      solution_explanation: string;
      expected_reasoning: string;
      visual_model_key: string;
      validation_note: string;
    }>("/api/v1/teacher/questions/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  saveQuestion: (payload: {
    topic_slug: string;
    grade_level: number;
    difficulty: "easy" | "medium" | "hard";
    stem: string;
    options: Record<string, unknown>[];
    check_expr: string;
    hint: string;
    solution_explanation: string;
    expected_reasoning: string;
  }) =>
    platformFetch<{ code: string; status: string }>("/api/v1/teacher/questions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  verifierStatus: () =>
    platformFetch<{
      primary_engine: string;
      optional_verifier: string;
      enabled: boolean;
      configured: boolean;
      real_student_data_allowed: boolean;
      note: string;
    }>("/api/v1/platform/verifier-status"),
};

export const adminApi = {
  overview: () =>
    platformFetch<{
      users_by_role: Record<string, number>;
      edges_by_status: Record<string, number>;
      invites_total: number;
      invites_unused: number;
      safety_terms_status: string;
      safety_terms_count: number;
    }>("/api/v1/admin/overview"),
  users: () =>
    platformFetch<
      {
        id: number;
        email: string;
        display_name: string;
        role: string;
        preferred_language: string;
        is_demo: boolean;
        is_active: boolean;
        created_at: string;
      }[]
    >("/api/v1/admin/users"),
  updateUserStatus: (userId: number, isActive: boolean) =>
    platformFetch<{ id: number; is_active: boolean }>(`/api/v1/admin/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: isActive }),
    }),
  invites: () =>
    platformFetch<
      {
        id: number;
        email_hint: string;
        school_name: string;
        used: boolean;
        used_at: string | null;
        expires_at: string;
        created_at: string;
      }[]
    >("/api/v1/admin/teacher-invites"),
  createInvite: (payload: { email_hint?: string; school_name?: string; expires_days?: number }) =>
    platformFetch<{
      id: number;
      invite_code: string;
      email_hint: string;
      school_name: string;
      expires_at: string;
      note: string;
    }>("/api/v1/admin/teacher-invites", { method: "POST", body: JSON.stringify(payload) }),
  catalogSummary: () =>
    platformFetch<Record<string, Record<string, number>>>("/api/v1/admin/catalog-summary"),
};
