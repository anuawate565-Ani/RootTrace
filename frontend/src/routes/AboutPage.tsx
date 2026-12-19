export function AboutPage() {
  return (
    <section className="rt-card rounded-2xl p-6 sm:p-8 space-y-5">
      <h1 className="text-2xl sm:text-3xl font-bold text-white">About RootTrace</h1>
      <p className="text-slate-200 leading-relaxed">
        RootTrace identifies patterns in written reasoning and quotes the supporting words.
        It suggests an idea to practise from an authored, draft prerequisite map, and shows
        a prerequisite path only when a human reviewer has approved it.
      </p>
      <div className="rounded-xl border border-slate-700 bg-slate-950/70 p-5 space-y-2.5">
        <h2 className="text-lg font-semibold text-white">Limits and measurement</h2>
        <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-200">
          <li>Accuracy has not been measured.</li>
          <li>RootTrace does not know what a student understands and does not measure learning.</li>
          <li>Rule-based analysis works on English explanations only (up to 500 characters).</li>
          <li>Diagnosis is limited to the six fraction demo items.</li>
        </ul>
      </div>
    </section>
  );
}
