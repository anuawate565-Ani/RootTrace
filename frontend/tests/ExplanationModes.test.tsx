import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import { QuestionDetailPage } from "../src/routes/QuestionDetailPage";

const ALL_ITEMS = [
  {
    id: "D01",
    stem: "Which is greater, 1/8 or 1/4?",
    visual: null,
    options: [
      { id: "A", label: "1/8", visual: null },
      { id: "B", label: "1/4", visual: null },
    ],
    reasoning_options: [
      { id: "D01_R1", label: "1/4 has fewer equal parts, so each part is larger than in 1/8." },
      { id: "D01_R2", label: "1/8 has a bigger bottom number, and 8 is greater than 4." },
      { id: "D01_R3", label: "I pictured a fraction bar or number line to compare them." },
      { id: "D01_R4", label: "I'm not sure how to compare these fractions." },
    ],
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

function activeStepNumber(): string | null {
  const nav = screen.getByRole("navigation", { name: "Diagnosis progress" });
  return nav.querySelector('li[aria-current="step"] span')?.textContent ?? null;
}

describe("Dual-mode explanation messaging and StepStrip rules", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("covers pattern_check vs no-pattern selection messaging, switching via Write in your own words without prefilling, and Step 2 -> 3 -> 4", async () => {
    const submittedBodies: Array<Record<string, unknown>> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url === "/api/v1/items") {
        return new Response(JSON.stringify(ALL_ITEMS), { status: 200 });
      }
      if (url === "/api/v1/demo-cases") {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url === "/api/v1/exercises/E01") {
        return new Response(JSON.stringify(EXERCISE_FIXTURE), { status: 200 });
      }
      if (url === "/api/v1/exercises/E01/attempts") {
        return new Response(
          JSON.stringify({ correct: true, explanation: "1/8 is smaller than 1/4." }),
          { status: 200 }
        );
      }
      if (url === "/api/v1/diagnoses") {
        const parsed = JSON.parse(String(init?.body)) as Record<string, unknown>;
        submittedBodies.push(parsed);

        if (parsed.explanation === "1/8 is greater because 8 is greater than 4.") {
          return new Response(
            JSON.stringify({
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
                  idea_to_practise: {
                    concept_id: "F2",
                    name: "What the top and bottom numbers count",
                  },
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
            }),
            { status: 200 }
          );
        }

        const hasPatternCheck = parsed.reasoning_option_id === "D01_R2";
        return new Response(
          JSON.stringify({
            content_version: "2026.12-draft",
            correctness: { is_correct: parsed.option_id === "B", correct_option_id: "B" },
            explanation: {
              status: parsed.explanation ? "analysed" : "not_provided",
              text: parsed.explanation ?? null,
              redactions: [],
              highlights: [],
            },
            findings: [],
            pattern_checks: hasPatternCheck
              ? [
                  {
                    misconception_id: "M01",
                    name: "Bigger bottom number, bigger fraction",
                    message:
                      "Your reasoning choice matches a common idea. Write your own explanation to check it.",
                  },
                ]
              : [],
            not_confirmed: [],
            notices: [],
            safety_message: null,
            mode: "rules_only",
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

    await waitFor(() =>
      expect(screen.getByText(/I'm not sure how to compare these fractions/)).toBeInTheDocument()
    );

    // 0. Selection mode with NO reasoning option chosen -> "Not provided", Step 2
    fireEvent.click(screen.getByLabelText("1/4"));
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() =>
      expect(screen.getByText("We need a little more reasoning")).toBeInTheDocument()
    );
    expect(screen.getByText("Not provided")).toBeInTheDocument();
    expect(activeStepNumber()).toBe("2");

    // 1 & 2. Misconception reasoning option + pattern check -> "Reasoning option selected", Step 2
    fireEvent.click(screen.getByLabelText(/bigger bottom number, and 8 is greater than 4/));
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));

    await waitFor(() =>
      expect(screen.getByText("Your answer suggests a possible pattern")).toBeInTheDocument()
    );
    expect(screen.getByText("Reasoning option selected")).toBeInTheDocument();
    expect(
      screen.getByText(/Your selected option records how you described your thinking/)
    ).toBeInTheDocument();
    expect(screen.getByText("Not confirmed yet")).toBeInTheDocument();
    expect(
      screen.getByText(
        /Your selected reasoning gives us a clue, but it does not confirm how you understood the concept/
      )
    ).toBeInTheDocument();
    expect(screen.queryByText("We found a possible misconception")).not.toBeInTheDocument();
    expect(activeStepNumber()).toBe("2");

    // 3. Correct reasoning option + no finding + no pattern check -> Step 2 + "We need a little more reasoning"
    fireEvent.click(screen.getByLabelText(/has fewer equal parts/));
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));

    await waitFor(() =>
      expect(screen.getByText("We need a little more reasoning")).toBeInTheDocument()
    );
    expect(activeStepNumber()).toBe("2");

    // 7 & 8. "Write in your own words" switches to Type mode, preserves answer, clears stale result & reasoning choice, does NOT prefill text
    fireEvent.click(screen.getByRole("button", { name: "Write in your own words" }));
    const textarea = screen.getByLabelText(/Explain your thinking/i) as HTMLTextAreaElement;
    expect(textarea).toBeInTheDocument();
    expect(textarea.value).toBe("");
    expect((screen.getByLabelText("1/4") as HTMLInputElement).checked).toBe(true);
    expect(screen.queryByText("We need a little more reasoning")).not.toBeInTheDocument();
    expect(activeStepNumber()).toBe("1");

    // 9. Switching back to Choose mode clears typed text and verifies previous reasoning selection was cleared
    fireEvent.change(textarea, { target: { value: "temporary typed text" } });
    fireEvent.click(screen.getByRole("button", { name: "Choose an option" }));
    expect(
      (screen.getByLabelText(/has fewer equal parts/) as HTMLInputElement).checked
    ).toBe(false);
    fireEvent.click(screen.getByRole("button", { name: "Type explanation" }));
    expect((screen.getByLabelText(/Explain your thinking/i) as HTMLTextAreaElement).value).toBe("");

    // 5. Typed explanation + no finding -> "Provided", Step 2
    fireEvent.change(screen.getByLabelText(/Explain your thinking/i), {
      target: { value: "I just guessed." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() => expect(submittedBodies).toHaveLength(4));
    expect(submittedBodies[1]).toEqual({
      item_id: "D01",
      option_id: "B",
      explanation: null,
      reasoning_option_id: "D01_R2",
    });
    expect(submittedBodies[3]).toEqual({
      item_id: "D01",
      option_id: "B",
      explanation: "I just guessed.",
      reasoning_option_id: null,
    });
    expect(screen.getByText("Provided")).toBeInTheDocument();
    expect(activeStepNumber()).toBe("2");

    // 4. Typed explanation + grounded finding -> "Provided", Step 3 + "We found a possible misconception"
    fireEvent.click(screen.getByLabelText("1/8"));
    fireEvent.change(screen.getByLabelText(/Explain your thinking/i), {
      target: { value: "1/8 is greater because 8 is greater than 4." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check my answer" }));
    await waitFor(() =>
      expect(screen.getByText("We found a possible misconception")).toBeInTheDocument()
    );
    expect(screen.getByText("Provided")).toBeInTheDocument();
    expect(
      screen.getByText(/Your explanation contains a clue that may be connected to this concept/)
    ).toBeInTheDocument();
    expect(activeStepNumber()).toBe("3");

    // 6. Exercise attempt after finding -> Step 4
    await waitFor(() => expect(screen.getByText("Practice: Pizza slices")).toBeInTheDocument());
    fireEvent.click(screen.getByLabelText("one of 4 equal slices"));
    fireEvent.click(screen.getByRole("button", { name: /^Check$/ }));
    await waitFor(() => expect(screen.getByText(/Good thinking/)).toBeInTheDocument());
    expect(activeStepNumber()).toBe("4");
  });
});
