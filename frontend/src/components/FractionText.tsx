import { Fragment } from "react";

const FRACTION_RE = /\b(\d+)\/(\d+)\b/g;

export function FractionToken({ num, den }: { num: string; den: string }) {
  return (
    <span className="inline-flex items-baseline font-semibold mx-0.5">
      <sup className="text-[0.78em] leading-none">{num}</sup>
      <span className="mx-[1px] text-[0.88em] text-violet-300">/</span>
      <sub className="text-[0.78em] leading-none">{den}</sub>
    </span>
  );
}

export function FractionText({ text }: { text: string }) {
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  const regex = new RegExp(FRACTION_RE.source, "g");

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(<Fragment key={`t-${lastIndex}`}>{text.slice(lastIndex, match.index)}</Fragment>);
    }
    parts.push(<FractionToken key={`f-${match.index}`} num={match[1]} den={match[2]} />);
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < text.length) {
    parts.push(<Fragment key={`t-${lastIndex}`}>{text.slice(lastIndex)}</Fragment>);
  }

  return <>{parts}</>;
}
