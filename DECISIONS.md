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
| 2026-10-22 | Tiered approval policy as a pure function: auto / approval / deny, default deny | Rules in the LLM prompt; approve everything | Can't be talked around; fail-safe asymmetry (block auto, unblock needs human); fully unit-tested || 2026-10-22 | Postgres 16 in Docker; integrity via FK/CHECK; NUMERIC money; cards store last4 only; UUID approval IDs | SQLite; floats; full card numbers; serial IDs | DB is the last line of defence; exact money; data minimisation; unguessable IDs |