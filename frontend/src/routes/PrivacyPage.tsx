export function PrivacyPage() {
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold text-slate-900">Privacy & Safety</h1>
      <ul className="list-disc pl-5 space-y-2 text-slate-800">
        <li>
          <strong>Stateless processing:</strong> Your explanation exists only in memory during the
          request. The server writes nothing to disk, a database, a cache, or a log.
        </li>
        <li>
          <strong>No tracking:</strong> RootTrace sets no cookies and uses no analytics,
          localStorage, sessionStorage, or third-party scripts.
        </li>
        <li>
          <strong>Redaction limits:</strong> Common patterns (emails, URLs, phone numbers,
          12-digit IDs, and PANs) are removed before analysis, but names, school names, roll
          numbers, and free-form identifiers cannot be detected reliably. Redaction is not
          anonymisation.
        </li>
        <li>
          <strong>Safety stop:</strong> A keyword screen checks for safety terms before any
          analysis. It is a keyword screen and not a safeguarding system.
        </li>
      </ul>
    </section>
  );
}
