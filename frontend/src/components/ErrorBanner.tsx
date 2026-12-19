export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="rounded-lg border-2 border-red-700 bg-red-50 p-4 text-red-950 font-medium"
    >
      {message}
    </div>
  );
}
