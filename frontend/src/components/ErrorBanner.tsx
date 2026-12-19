import { AlertTriangleIcon } from "./Icons";

export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-xl border border-rose-400/60 bg-rose-950/80 p-4 text-rose-100 font-medium"
    >
      <AlertTriangleIcon className="h-5 w-5 shrink-0 mt-0.5 text-rose-300" />
      <span>{message}</span>
    </div>
  );
}
