import { highlight } from "../src/lib/highlight";
import type { HighlightSpan } from "../src/lib/types";

describe("highlight", () => {
  it("reproduces input text exactly and drops overlapping spans", () => {
    const text = "1/8 is greater because 8 is greater than 4.";
    const spans: HighlightSpan[] = [
      { start: 23, end: 42, misconception_id: "M01", source: "rule" }, // "8 is greater than 4"
      { start: 23, end: 35, misconception_id: "M01", source: "rule" }, // shorter overlap
      { start: 28, end: 42, misconception_id: "M01", source: "rule" }, // inside overlap
    ];
    const segments = highlight(text, spans);
    expect(segments.map((s) => s.text).join("")).toBe(text);
    const highlighted = segments.filter((s) => s.highlighted);
    expect(highlighted).toHaveLength(1);
    expect(highlighted[0].text).toBe("8 is greater than 4");
  });
});
