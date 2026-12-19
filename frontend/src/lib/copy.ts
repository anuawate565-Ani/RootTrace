export const NOTICE_MESSAGES: Record<string, string> = {
  personal_details_removed: "Personal details were removed from your explanation.",
  more_reasoning_needed:
    "Add a short sentence explaining your answer so RootTrace can look for reasoning patterns.",
  explanation_conflicts_with_answer:
    "Your chosen answer is correct, though your written explanation suggests a pattern worth checking.",
  not_analysed_language:
    "Rule-based analysis currently supports English explanations only. Your Devanagari explanation was not analysed.",
  llm_skipped: "Optional verifier check was skipped.",
  llm_unavailable: "Optional verifier was unavailable; showing rule-based results only.",
};

export const NOT_CONFIRMED_REASONS: Record<string, string> = {
  negated: "Your explanation negated this idea, so it was not flagged as a finding.",
  not_found_by_verifier: "No supporting evidence was found in your explanation.",
  ungrounded: "A candidate match could not be grounded to exact words in your explanation.",
};

export const EXPLANATION_STATUS_LABELS: Record<string, string> = {
  not_provided: "Not provided",
  analysed: "Provided",
  not_analysed_language: "Not analysed (language)",
  safety_stop: "Safety stop",
};

export const DRAFT_BADGE_TEXT = "Draft: not yet reviewed by a teacher.";
export const EXPLANATION_WARNING_TEXT =
  "Please don't write your name, school, phone number, email or address.";
