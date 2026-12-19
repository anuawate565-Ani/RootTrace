import { NOTICE_MESSAGES } from "../lib/copy";

export function NoticeList({ notices }: { notices: string[] }) {
  if (notices.length === 0) return null;
  return (
    <ul aria-label="Notices" className="space-y-2">
      {notices.map((code) => (
        <li
          key={code}
          className="rounded border border-sky-300 bg-sky-50 px-3 py-2 text-sm text-sky-950"
        >
          {NOTICE_MESSAGES[code] ?? code}
        </li>
      ))}
    </ul>
  );
}
