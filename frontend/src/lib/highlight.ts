import type { HighlightSpan } from "./types";

export interface TextSegment {
  text: string;
  highlighted: boolean;
  misconceptionId?: string;
}

export function highlight(text: string, spans: HighlightSpan[]): TextSegment[] {
  if (!text) return [];
  const valid = spans
    .filter((s) => s.start >= 0 && s.end > s.start && s.end <= text.length)
    .slice()
    .sort((a, b) => a.start - b.start || (b.end - b.start) - (a.end - a.start));

  const kept: HighlightSpan[] = [];
  let cursor = 0;
  for (const span of valid) {
    if (span.start < cursor) continue;
    kept.push(span);
    cursor = span.end;
  }

  const segments: TextSegment[] = [];
  let pos = 0;
  for (const span of kept) {
    if (span.start > pos) {
      segments.push({ text: text.slice(pos, span.start), highlighted: false });
    }
    segments.push({
      text: text.slice(span.start, span.end),
      highlighted: true,
      misconceptionId: span.misconception_id,
    });
    pos = span.end;
  }
  if (pos < text.length) {
    segments.push({ text: text.slice(pos), highlighted: false });
  }
  return segments;
}
