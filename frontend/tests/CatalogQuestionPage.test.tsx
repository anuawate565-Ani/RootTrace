import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import { CatalogQuestionPage } from "../src/routes/student/CatalogQuestionPage";
import { catalogApi, type CatalogDiagnosisResult } from "../src/lib/platformApi";

vi.mock("../src/lib/auth", () => ({
  useAuth: () => ({
    user: { id: 2, display_name: "Ananya Demo", role: "student" },
  }),
}));

const MOCK_QUESTION = {
  code: "INT-6-01",
  stem: "What is -3 + 5?",
  grade_level: 6,
  topic_slug: "c6-integers",
  topic_title: "Integers",
  concept_code: "I2",
  concept_name: "Adding integers",
  difficulty: "easy" as const,
  question_type: "mcq" as const,
  hint: "Start at -3 and hop 5 units right.",
  visual_model_key: "integers",
  visual_config: null,
  status: "draft",
  source: "curated",
  options: [
    { key: "A", label: "2" },
    { key: "B", label: "-8" },
  ],
  reasoning_options: [],
  related_question_codes: [],
};

function makeResult(overrides: Partial<CatalogDiagnosisResult>): CatalogDiagnosisResult {
  return {
    persisted: true,
    diagnosis_result_id: 1,
    question_code: "INT-6-01",
    selected_option_key: "A",
    correct_option_key: "A",
    correct_answer_label: "2",
    is_correct: true,
    outcome: "correct",
    confidence_label: "not_applicable",
    is_partially_correct: false,
    explanation: {
      status: "analysed",
      text: "I got 2 because I added 3 and 5, then subtracted 6.",
      redactions: [],
      highlights: [],
    },
    findings: [],
    pattern_checks: [],
    not_confirmed: [],
    notices: ["reasoning_not_validated"],
    trace: { status: "no_reviewed_path", message: "No reviewed path yet.", steps: [] },
    recommended_concept_code: null,
    recommended_exercise_code: null,
    recommended_visual_key: "integers",
    solution_explanation: "-3 + 5 = 2 on the integer number line.",
    expected_reasoning: "Start at -3 and move 5 units right: 3 steps reach 0, and 2 more reach 2.",
    summary_message:
      "Your answer is correct, though RootTrace could not verify that your written reasoning supports it.",
    safety_message: null,
    mode: "rules_only",
    badges_earned: [],
    ...overrides,
  };
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/solve/INT-6-01"]}>
      <Routes>
        <Route path="/solve/:code" element={<CatalogQuestionPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe("CatalogQuestionPage explanation display and lifecycle", () => {
  beforeEach(() => {
    vi.spyOn(catalogApi, "question").mockResolvedValue(MOCK_QUESTION);
    vi.spyOn(catalogApi, "latestAttempt").mockResolvedValue(null);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("separates student explanation from suggested solution and replaces stale results on resubmit", async () => {
    const submitSpy = vi
      .spyOn(catalogApi, "submitAttempt")
      .mockResolvedValueOnce(makeResult({ diagnosis_result_id: 18 }))
      .mockResolvedValueOnce(
        makeResult({
          diagnosis_result_id: 19,
          explanation: {
            status: "analysed",
            text: "Start at -3 and move 5 steps right on the number line.",
            redactions: [],
            highlights: [],
          },
          notices: [],
          summary_message:
            "Your answer is correct, and no misconception cues were confirmed in your explanation.",
        })
      );

    renderPage();
    expect(await screen.findByRole("heading", { name: "What is -3 + 5?" })).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText("2"));
    fireEvent.change(screen.getByLabelText("Your explanation"), {
      target: { value: "I got 2 because I added 3 and 5, then subtracted 6." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));

    const submittedBox = await screen.findByLabelText("Your submitted explanation");
    expect(submittedBox).toHaveTextContent(
      "I got 2 because I added 3 and 5, then subtracted 6."
    );
    expect(submittedBox).not.toHaveTextContent("-3 + 5 = 2 on the integer number line.");

    const solutionBox = screen.getByLabelText("Suggested solution and expected reasoning");
    expect(solutionBox).toHaveTextContent("-3 + 5 = 2 on the integer number line.");
    expect(screen.getByText(/Answer correctness does not confirm your reasoning method/i)).toBeInTheDocument();

    // Second submission must replace the first explanation cleanly
    fireEvent.change(screen.getByLabelText("Your explanation"), {
      target: { value: "Start at -3 and move 5 steps right on the number line." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));

    await waitFor(() => {
      expect(screen.getByLabelText("Your submitted explanation")).toHaveTextContent(
        "Start at -3 and move 5 steps right on the number line."
      );
    });
    expect(screen.getByLabelText("Your submitted explanation")).not.toHaveTextContent(
      "then subtracted 6"
    );
    expect(submitSpy).toHaveBeenCalledTimes(2);
  });

  it("shows no-explanation message and clears sensitive textarea on safety stop", async () => {
    vi.spyOn(catalogApi, "submitAttempt")
      .mockResolvedValueOnce(
        makeResult({
          explanation: { status: "not_provided", text: null, redactions: [], highlights: [] },
        })
      )
      .mockResolvedValueOnce(
        makeResult({
          is_correct: null,
          outcome: "safety_stop",
          explanation: { status: "safety_stop", text: null, redactions: [], highlights: [] },
          safety_message: "Talk to a trusted adult right now.",
          solution_explanation: null,
          expected_reasoning: null,
        })
      );

    renderPage();
    await screen.findByRole("heading", { name: "What is -3 + 5?" });
    fireEvent.click(screen.getByLabelText("2"));
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    expect(await screen.findByText("No written explanation was provided.")).toBeInTheDocument();

    const textarea = screen.getByLabelText("Your explanation") as HTMLTextAreaElement;
    fireEvent.change(textarea, { target: { value: "fixture_unsafe_word" } });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    expect(await screen.findByText("Talk to a trusted adult right now.")).toBeInTheDocument();
    expect(textarea.value).toBe("");
  });

  it("displays latest saved attempt on page reload", async () => {
    vi.spyOn(catalogApi, "latestAttempt").mockResolvedValue({
      attempt_id: 18,
      diagnosis_result_id: 18,
      question_code: "INT-6-01",
      selected_option_key: "A",
      is_correct: true,
      outcome: "correct",
      confidence_label: "not_applicable",
      explanation: {
        status: "analysed",
        text: "Saved text from previous session.",
        redactions: [],
      },
      findings: [],
      pattern_checks: [],
      solution_explanation: "-3 + 5 = 2 on the integer number line.",
      expected_reasoning: null,
      summary_message: "Saved.",
      created_at: "2026-12-26T08:41:30.501192",
    });

    renderPage();
    expect(await screen.findByText("Saved text from previous session.")).toBeInTheDocument();
    expect(screen.getByText(/Latest saved attempt #18/i)).toBeInTheDocument();
  });
});
