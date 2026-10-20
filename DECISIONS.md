# Decisions & Failures Log
Write here as you go. This becomes the strongest part of your README.

| Date | Decision / Failure | Alternatives | Why / What I learned |
|---|---|---|---|
| | Access control in tool layer, not prompt | Prompt instructions | LLM output is untrusted input |
| | Fraud decided by rules; LLM only explains | LLM judges fraud | Deterministic, testable, auditable |
| | Block auto-allowed, unblock needs approval | Treat both equally | Fail-safe asymmetry |
