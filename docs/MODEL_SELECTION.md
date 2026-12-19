# Antigravity Model Selection Reference

Per Section 3 of the Master Implementation Prompt:

- **Hydrogen**, **Neon**, and **Carbon** are **Antigravity IDE model-selector options only**.
- They are **not** software frameworks, databases, libraries, APIs, or hosting providers.
- They must **never** be referenced in application code, dependencies, configuration files, environment variables, Dockerfiles, or deployment scripts.

## Runtime LLM Scope

RootTrace's runtime optional verifier (Milestone M9) uses **Gemini only** via its documented REST endpoint (`LLM_ENABLED=false` by default). Model-selector choices in the developer IDE are orthogonal to RootTrace's runtime architecture.
