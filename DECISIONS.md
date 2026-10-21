# Decisions & Failures Log
Write here as you go. This becomes the strongest part of your README.

| Date | Decision / Failure | Alternatives | Why / What I learned |
|---|---|---|---|
| | Access control in tool layer, not prompt | Prompt instructions | LLM output is untrusted input |
| | Fraud decided by rules; LLM only explains | LLM judges fraud | Deterministic, testable, auditable |
| | Block auto-allowed, unblock needs approval | Treat both equally | Fail-safe asymmetry |

| 2026-10-21 | Config via pydantic-settings + .env; secrets gitignored | Hard-coded values, os.getenv | Typed + validated at startup (fail fast); secrets never reach GitHub |
| 2026-10-21 | Fraud scored by 4 deterministic rules; LLM only explains | LLM judges fraud; ML model | Testable, explainable, can't be prompt-injected; ML is a later upgrade |
| 2026-10-21 | Regex + Luhn PII masking before LLM and logs; stable tokens | Presidio/NER; no masking | Fast, deterministic, testable; Presidio is a later upgrade for names/addresses |