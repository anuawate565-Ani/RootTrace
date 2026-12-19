import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { ExplanationBox } from "../src/components/ExplanationBox";
import { FractionText } from "../src/components/FractionText";
import { FractionVisual, formatVisualLabel } from "../src/components/FractionVisual";
import { StepStrip } from "../src/components/StepStrip";
import { TraceCard } from "../src/components/TraceCard";
import { ApiClientError, mapErrorMessage } from "../src/lib/api";
import {
  EXPLANATION_STATUS_LABELS,
  EXPLANATION_WARNING_TEXT,
  NOT_CONFIRMED_REASONS,
  NOTICE_MESSAGES,
} from "../src/lib/copy";

const FORBIDDEN = [
  "learning gain",
  "improves learning",
  "students learn faster",
  "mastery",
  "proven",
  "fix the foundation",
  "knows what you understand",
  "reads your mind",
  "measures understanding",
];

describe("Frontend components and copy rules", () => {
  it("contains no forbidden claims in copy constants", () => {
    const allCopy = [
      ...Object.values(NOTICE_MESSAGES),
      ...Object.values(NOT_CONFIRMED_REASONS),
      ...Object.values(EXPLANATION_STATUS_LABELS),
      EXPLANATION_WARNING_TEXT,
    ]
      .join(" ")
      .toLowerCase();
    for (const phrase of FORBIDDEN) {
      expect(allCopy).not.toContain(phrase);
    }
  });

  it("renders FractionVisual with equal and unequal aria-labels", () => {
    const { rerender } = render(
      <FractionVisual visual={{ kind: "bar", equal_parts: true, parts: 3, shaded: 1 }} />
    );
    expect(
      screen.getByRole("img", { name: "Bar split into 3 equal parts, 1 shaded." })
    ).toBeInTheDocument();

    rerender(
      <FractionVisual
        visual={{
          kind: "bar",
          equal_parts: false,
          parts: 3,
          shaded: 1,
          widths: [0.2, 0.3, 0.5],
        }}
      />
    );
    expect(
      formatVisualLabel({ kind: "bar", equal_parts: false, parts: 3, shaded: 1 })
    ).toBe("Bar split into 3 unequal parts, 1 shaded.");
  });

  it("updates ExplanationBox live character counter", () => {
    function Wrapper() {
      const [val, setVal] = useState("");
      return <ExplanationBox value={val} onChange={setVal} />;
    }
    render(<Wrapper />);
    const textarea = screen.getByLabelText(/Explain your thinking/i);
    fireEvent.change(textarea, { target: { value: "8 is bigger" } });
    expect(screen.getByText("11 / 500 characters")).toBeInTheDocument();
  });

  it("maps API errors to plain-language messages", () => {
    expect(mapErrorMessage(new ApiClientError(429, "rate_limited", "limit"))).toMatch(
      /Too many requests/i
    );
    expect(mapErrorMessage(new ApiClientError(413, "payload_too_large", "big"))).toMatch(
      /too large/i
    );
    expect(mapErrorMessage(new Error("boom"))).toMatch(/Something went wrong/i);
  });

  it("renders the exact no-reviewed-path message", () => {
    render(
      <TraceCard
        trace={{
          status: "no_reviewed_path",
          message: "No reviewed prerequisite path is available yet.",
          steps: [],
        }}
      />
    );
    expect(
      screen.getByText("No reviewed prerequisite path is available yet.")
    ).toBeInTheDocument();
  });

  it("preserves accessible plain text inside FractionText and renders StepStrip", () => {
    render(
      <div>
        <span data-testid="stem">
          <FractionText text="Which is greater, 3/8 or 2/5?" />
        </span>
        <StepStrip activeStep={2} />
      </div>
    );
    expect(screen.getByTestId("stem").textContent).toContain("3/8");
    expect(screen.getByTestId("stem").textContent).toContain("2/5");
    expect(screen.getByText("Understand")).toBeInTheDocument();
  });
});
