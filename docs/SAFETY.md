# RootTrace — Safety & Redaction Limits

## Safety Stop

- Before any analysis or optional verifier call, RootTrace performs a whole-word, case-insensitive check against `content/safety/terms.json`.
- On a match, RootTrace halts immediately, returns no correctness result, no findings, no pattern checks, and no explanation text, and displays `content/safety/message.md`.
- **Important limitation:** This is a keyword screen and **not** a safeguarding system. `content/safety/terms.json` is a placeholder until reviewed by a safeguarding reviewer, and any regional helpline number must be inserted and verified by a human.

## Redaction Limits

- RootTrace redacts `email`, `url`, `mobile` (Indian 10-digit numbers), `identifier_12` (three 4-digit groups), and `pan` patterns before analysis or any LLM call, while preserving fractions, decimals, calculations, and dates.
- **Important limitation:** Names, school names, roll numbers, and free-form identifiers cannot be detected reliably. **Redaction is not anonymisation.**
