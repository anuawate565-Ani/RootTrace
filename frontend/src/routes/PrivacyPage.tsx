export function PrivacyPage() {
  return (
    <section className="rt-card rounded-2xl p-6 sm:p-8 space-y-5">
      <h1 className="text-2xl sm:text-3xl font-bold text-white">Privacy &amp; Safety</h1>
      <ul className="list-disc pl-5 space-y-3 text-slate-200">
        <li>
          <strong className="text-white">Stateless processing:</strong> Your explanation exists
          only in memory during the request. The server writes nothing to disk, a database, a
          cache, or a log.
        </li>
        <li>
          <strong className="text-white">No tracking:</strong> RootTrace sets no cookies and uses
          no analytics, localStorage, sessionStorage, or third-party scripts.
        </li>
        <li>
          <strong className="text-white">Redaction limits:</strong> Common patterns (emails, URLs,
          phone numbers, 12-digit IDs, and PANs) are removed before analysis, but names, school
          names, roll numbers, and free-form identifiers cannot be detected reliably. Redaction
          is not anonymisation.
        </li>
        <li>
          <strong className="text-white">Safety stop:</strong> A keyword screen checks for safety
          terms before any analysis. It is a keyword screen and not a safeguarding system.
        </li>
      </ul>
    </section>
  );
}
