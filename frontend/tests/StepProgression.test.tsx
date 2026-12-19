import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import { QuestionDetailPage } from "../src/routes/QuestionDetailPage";

const ITEMS_FIXTURE = [
  {
    id: "D01",
    stem: "Which is greater, 1/8 or 1/4?",
    visual: null,
    options: [
      { id: "A", label: "1/8", visual: null },
      { id: "B", label: "1/4", visual: null },
    ],
    reasoning_options: [
      { id: "D01_R1", label: "1/4 has fewer equal parts." },
    ],
    status: "draft",
  },
  {
    id: "D02",
    stem: "Which is greater, 3/8 or 2/5?",
    visual: null,
    options: [
      { id: "A", label: "3/8", visual: null },
      { id: "B", label: "2/5", visual: null },
    ],
    reasoning_options: [],
    status: "draft",
  },
];

const EXERCISE_FIXTURE = {
  id: "E01",
  title: "Pizza slices",
  prompt: "Same pizza: is one of 4 equal slices or one of 8 equal slices bigger?",
  visual: null,
  options: [
    { id: "A", label: "one of 4 equal slices", visual: null },
    { id: "B", label: "one of 8 equal slices", visual: null },
    { id: "C", label: "they are the same size", visual: null },
  ],
  content_version: "2026.12-draft",
  status: "draft",
};

const ZERO_FINDING_RESPONSE = {
  content_version: "2026.12-draft",
  correctness: { is_correct: false, correct_option_id: "B" },
  explanation: { status: "not_provided", text: null, redactions: [], highlights: [] },
  findings: [],
  pattern_checks: [
    {
      misconception_id: "M01",
      name: "Bigger bottom number, bigger fraction",
      message: "Your answer matches a common idea. Explain your thinking to check it.",
    },
  ],
  not_confirmed: [],
  notices: ["more_reasoning_needed"],
  safety_message: null,
  mode: "rules_only",
};

const FINDING_NO_PATH_RESPONSE = {
  content_version: "2026.12-draft",
  correctness: { is_correct: false, correct_option_id: "B" },
  explanation: {
    status: "analysed",
    text: "1/8 is greater because 8 is greater than 4.",
    redactions: [],
    highlights: [{ start: 23, end: 42, misconception_id: "M01", source: "rule" }],
  },
  findings: [
    {
      misconception_id: "M01",
      name: "Bigger bottom number, bigger fraction",
      student_message:
        "Your explanation suggests that a bigger bottom number makes a fraction bigger.",
      strength: "choice_and_explanation",
      strength_label: "Seen in your answer and your explanation",
      quote: "8 is greater than 4",
      span: { start: 23, end: 42 },
      idea_to_practise: { concept_id: "F2", name: "What the top and bottom numbers count" },
      trace: {
        status: "no_reviewed_path",
        message: "No reviewed prerequisite path is available yet.",
        steps: [],
      },
      exercise_id: "E01",
    },
  ],
  pattern_checks: [],
  not_confirmed: [],
  notices: [],
  safety_message: null,
  mode: "rules_only",
};

function activeStepNumber(): string | null {
  const nav = screen.getByRole("navigation", { name: "Diagnosis progress" });
  const activeItem = nav.querySelector('li[aria-current="step"]');
  return activeItem?.querySelector("span")?.textContent ?? null;
}

describe("StepStrip progression on QuestionDetailPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("progresses cleanly through Steps 1 -> 2 -> 3 -> 4 and resets on Clear/re-submit", async () => {
    let diagnosisMode: "zero_findings" | "finding_no_path" = "zero_findings";

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url === "/api/v1/items") {
        return new Response(JSON.stringify(ITEMS_FIXTURE), { status: 200 });
      }
      if (url === "/api/v1/demo-cases") {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url === "/api/v1/diagnoses") {
        const body =
          diagnosisMode === "zero_findings"
            ? ZERO_FINDING_RESPONSE
            : FINDING_NO_PATH_RESPONSE;
        return new Response(JSON.stringify(body), { status: 200 });
      }
      if (url === "/api/v1/exercises/E01") {
        return new Response(JSON.stringify(EXERCISE_FIXTURE), { status: 200 });
      }
      if (url === "/api/v1/exercises/E01/attempts") {
        return new Response(
          JSON.stringify({
            correct: false,
            hint: "Think about sharing one pizza among more people.",
          }),
          { status: 200 }
        );
      }
      throw new Error(`Unexpected fetch URL: ${url}`);
    });

    render(
      <MemoryRouter initialEntries={["/questions/D01"]}>
        <Routes>
          <Route path="/questions/:itemId" element={<QuestionDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Which is greater/)).toBeInTheDocument());

    // Step 1: No result
    expect(activeStepNumber()).toBe("1");

    // Step 2: Submit with zero findings
    fireEvent.click(screen.getByLabelText("1/8"));
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() => expect(screen.getByText("Pattern check")).toBeInTheDocument());
    expect(activeStepNumber()).toBe("2");

    // Step 3: Switch to Type explanation and submit with finding (no_reviewed_path) — ExercisePanel mounts, still Step 3
    diagnosisMode = "finding_no_path";
    fireEvent.click(screen.getByRole("button", { name: "Type explanation" }));
    fireEvent.change(screen.getByLabelText(/Explain your thinking/i), {
      target: { value: "1/8 is greater because 8 is greater than 4." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() =>
      expect(screen.getByText("No reviewed prerequisite path is available yet.")).toBeInTheDocument()
    );
    await waitFor(() => expect(screen.getByText("Practice: Pizza slices")).toBeInTheDocument());
    expect(activeStepNumber()).toBe("3");

    // Step 4: Submit first exercise attempt -> transitions to Step 4
    fireEvent.click(screen.getByLabelText("one of 8 equal slices"));
    fireEvent.click(screen.getByRole("button", { name: /^Check$/ }));
    await waitFor(() => expect(screen.getByText(/Hint:/)).toBeInTheDocument());
    expect(activeStepNumber()).toBe("4");

    // Submitting a new diagnosis resets hasPractised back to Step 3 (not stuck at Step 4)
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() => expect(activeStepNumber()).toBe("3"));

    // Resetting via Clear returns to Step 1
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(activeStepNumber()).toBe("1");
  });
});
