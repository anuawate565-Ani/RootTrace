export function LoadingState({ message = "Loading..." }: { message?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="rt-card rounded-2xl p-6 text-slate-200 flex items-center gap-3"
    >
      <span
        aria-hidden="true"
        className="h-4 w-4 rounded-full border-2 border-violet-400 border-t-transparent animate-spin"
      />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rt-card rounded-2xl p-6 space-y-3 text-slate-200">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <p className="text-sm text-slate-300">{description}</p>
      {action ? <div className="pt-1">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="rt-card rounded-2xl border-rose-400/50 bg-rose-950/50 p-6 text-sm text-rose-100"
    >
      {message}
    </div>
  );
}
