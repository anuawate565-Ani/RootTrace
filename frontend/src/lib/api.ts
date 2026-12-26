import type {
  ApiErrorEnvelope,
  DemoCase,
  DiagnosisResponse,
  ExerciseAttemptResult,
  ExerciseView,
  Item,
} from "./types";

export class ApiClientError extends Error {
  code: string;
  status: number;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function mapErrorMessage(err: unknown): string {
  if (err instanceof ApiClientError) {
    if (err.code === "rate_limited") {
      return "Too many requests right now. Please wait a moment and try again.";
    }
    if (err.code === "payload_too_large") {
      return "Your submission is too large. Please shorten your explanation.";
    }
    return err.message;
  }
  return "Something went wrong while contacting the server. Please try again.";
}

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)rt_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? "GET").toUpperCase();
  const isUnsafe = method === "POST" || method === "PUT" || method === "PATCH" || method === "DELETE";
  const csrf = isUnsafe ? getCsrfToken() : null;
  const resp = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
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
      // keep fallback message
    }
    throw new ApiClientError(resp.status, code, message);
  }
  return (await resp.json()) as T;
}

export function fetchItems(): Promise<Item[]> {
  return requestJson<Item[]>("/api/v1/items");
}

export function fetchDemoCases(): Promise<DemoCase[]> {
  return requestJson<DemoCase[]>("/api/v1/demo-cases");
}

export function submitDiagnosis(payload: {
  item_id: string;
  option_id: string;
  explanation: string | null;
  reasoning_option_id?: string | null;
}): Promise<DiagnosisResponse> {
  return requestJson<DiagnosisResponse>("/api/v1/diagnoses", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchExercise(exerciseId: string): Promise<ExerciseView> {
  return requestJson<ExerciseView>(`/api/v1/exercises/${encodeURIComponent(exerciseId)}`);
}

export function submitExerciseAttempt(
  exerciseId: string,
  payload: { option_id: string; attempt: 1 | 2 }
): Promise<ExerciseAttemptResult> {
  return requestJson<ExerciseAttemptResult>(
    `/api/v1/exercises/${encodeURIComponent(exerciseId)}/attempts`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}
