# RootTrace — Privacy Notice & Data-Use Record

## Stateless Processing

- Student explanations exist only in memory during a single HTTP request.
- The server writes nothing to disk, a database, a cache, or a log.
- The browser keeps typed text only in React component state (`localStorage`, `sessionStorage`, and cookies are not used) and clears it on navigation.

## Logging

- Access logs emit JSON lines containing only `request_id`, `route`, `status`, and `latency_ms` (plus `provider` and `outcome` when the optional verifier runs).
- Explanation text, matched words, redaction matches, provider response bodies, and API keys are never logged.

## Optional Gemini Verifier Data-Use Terms

- **Default:** `LLM_ENABLED=false`, `LLM_ALLOW_REAL_STUDENT_DATA=false`.
- **Production rule:** `APP_ENV=production` refuses `LLM_ALLOW_REAL_STUDENT_DATA=true` at startup.
- **Data-use terms verification:** TODO — before enabling `LLM_ALLOW_REAL_STUDENT_DATA=true` in any non-production environment, a human reviewer must verify Gemini's current data-use terms and record the date and reviewer name here.
