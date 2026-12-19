export function AboutPage() {
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold text-slate-900">About RootTrace</h1>
      <p className="text-slate-800">
        RootTrace identifies patterns in written reasoning and quotes the supporting words.
        It suggests an idea to practise from an authored, draft prerequisite map, and shows
        a prerequisite path only when a human reviewer has approved it.
      </p>
      <div className="rounded-lg border border-slate-300 bg-white p-5 space-y-2">
        <h2 className="text-lg font-semibold text-slate-900">Limits and measurement</h2>
        <ul className="list-disc pl-5 space-y-1 text-sm text-slate-800">
          <li>Accuracy has not been measured.</li>
          <li>RootTrace does not know what a student understands and does not measure learning.</li>
          <li>Rule-based analysis works on English explanations only (up to 500 characters).</li>
          <li>Diagnosis is limited to the six fraction demo items.</li>
        </ul>
      </div>
    </section>
  );
}
