export interface VisualSpec {
  kind: "bar";
  equal_parts: boolean;
  parts: number;
  shaded: number;
  widths?: number[] | null;
}

export interface ItemOption {
  id: string;
  label: string;
  visual?: VisualSpec | null;
}

export interface ReasoningOption {
  id: string;
  label: string;
}

export interface Item {
  id: string;
  stem: string;
  visual?: VisualSpec | null;
  options: ItemOption[];
  reasoning_options: ReasoningOption[];
  status: string;
}

export interface DemoCase {
  id: string;
  label: string;
  item_id: string;
  option_id: string;
  explanation: string | null;
}

export interface HighlightSpan {
  start: number;
  end: number;
  misconception_id: string;
  source: "rule" | "verifier";
}

export interface ConceptRef {
  concept_id: string;
  name: string;
}

export interface TraceResult {
  status: "reviewed_path" | "no_reviewed_path" | "not_needed";
  message: string;
  steps: ConceptRef[];
}

export interface Finding {
  misconception_id: string;
  name: string;
  student_message: string;
  strength: "choice_and_explanation" | "explanation_only";
  strength_label: string;
  quote: string;
  span: { start: number; end: number };
  idea_to_practise: ConceptRef;
  trace: TraceResult;
  exercise_id: string;
}

export interface PatternCheck {
  misconception_id: string;
  name: string;
  message: string;
}

export interface NotConfirmed {
  misconception_id: string;
  reason: "negated" | "not_found_by_verifier" | "ungrounded";
}

export interface DiagnosisResponse {
  content_version: string;
  correctness: { is_correct: boolean; correct_option_id: string } | null;
  explanation: {
    status: "not_provided" | "analysed" | "not_analysed_language" | "safety_stop";
    text: string | null;
    redactions: string[];
    highlights: HighlightSpan[];
  };
  findings: Finding[];
  pattern_checks: PatternCheck[];
  not_confirmed: NotConfirmed[];
  notices: string[];
  safety_message: string | null;
  mode: "rules_only" | "rules_plus_verifier";
}

export interface ExerciseView {
  id: string;
  title: string;
  prompt: string;
  visual?: VisualSpec | null;
  options: { id: string; label: string; visual?: VisualSpec | null }[];
  content_version: string;
  status: string;
}

export interface ExerciseAttemptResult {
  correct: boolean;
  hint?: string | null;
  explanation?: string | null;
  correct_option_id?: string | null;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    request_id: string;
  };
}
