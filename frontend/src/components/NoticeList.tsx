import { NOTICE_MESSAGES } from "../lib/copy";
import { InfoIcon } from "./Icons";

export function NoticeList({ notices }: { notices: string[] }) {
  if (notices.length === 0) return null;
  return (
    <ul aria-label="Notices" className="space-y-2">
      {notices.map((code) => (
        <li
          key={code}
          className="flex items-start gap-2.5 rounded-xl border border-sky-400/40 bg-sky-950/60 px-3.5 py-2.5 text-sm text-sky-100"
        >
          <InfoIcon className="h-4 w-4 shrink-0 mt-0.5 text-sky-300" />
          <span>{NOTICE_MESSAGES[code] ?? code}</span>
        </li>
      ))}
    </ul>
  );
}
