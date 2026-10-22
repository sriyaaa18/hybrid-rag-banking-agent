# Decisions & Failures Log

| Date | Decision / Failure | Alternatives | Why / What I learned |
|---|---|---|---|
| 2026-10-21 | Config via pydantic-settings + .env; secrets gitignored | Hard-coded values, os.getenv | Typed + validated at startup (fail fast); secrets never reach GitHub |
| 2026-10-21 | Fraud scored by 4 deterministic rules; LLM only explains | LLM judges fraud; ML model | Testable, explainable, can't be prompt-injected; ML is a later upgrade |
| 2026-10-21 | Regex + Luhn PII masking before LLM and logs; stable tokens | Presidio/NER; no masking | Fast, deterministic, testable; Presidio is a later upgrade for names/addresses |
| 2026-10-22 | Tiered approval policy as a pure function: auto / approval / deny, default deny | Rules in the LLM prompt; approve everything | Can't be talked around; fail-safe asymmetry (block auto, unblock needs human); fully unit-tested |
| 2026-10-22 | Postgres 16 in Docker; integrity via FK/CHECK; NUMERIC money; cards store last4 only; UUID approval IDs | SQLite; floats; full card numbers; serial IDs | DB is the last line of defence; exact money; data minimisation; unguessable IDs |
| 2026-10-22 | Pooled psycopg helper; every query parameterised (%s); seed in one transaction, fixed random seeds | f-string SQL; new connection per query | Prevents SQL injection; reuses connections; all-or-nothing, reproducible seed data |
| 2026-10-22 | FAILURE: amount_anomaly weight 30 < medium threshold 35, so C1004 (Rs 95,000 anomaly) scored "low" | Lower the threshold; leave it | Found by running rules on seeded data, not by unit tests; raised weight to 35 + regression test |
| 2026-10-22 | Access control in the tool layer: customer_id comes from auth, never from LLM output; every query filters by it | Instructions in the prompt; let the LLM pass customer_id | LLM output is untrusted input; a tricked model still can't read other customers' data |
| 2026-10-22 | Demo header auth behind one function; audit log append-only and PII-masked | JWT now; unmasked logs | Honest scope for a demo; single place to upgrade to JWT; logs never hold raw PII |
| 2026-10-22 | FastAPI with thin endpoints; auth via Depends on every route; every data access audited; /api/v1 versioning | Logic inside endpoints; manual header checks per route | One trusted identity source; business logic unit-testable without HTTP; full access trail |
| 2026-10-22 | FAILURE: closing the pool on shutdown left a dead pool for later callers (a test after the API tests crashed) | Never close; restart process | Added close_pool() that closes AND resets, so the next get_pool() starts fresh |
| 2026-10-22 | Heading + paragraph chunking (max 900 chars) with stable chunk ids; hybrid search merged by RRF (k=60) | Fixed-size chunks; adding raw scores | Sentences never cut; headings give citations; RRF needs no score calibration and rewards agreement |
| 2026-10-22 | FAILURE: closing the pool on shutdown left a dead pool for later callers (a test after the API tests crashed) | Never close; restart process | Added close_pool() that closes AND resets, so the next get_pool() starts fresh |
| 2026-10-22 | Local all-MiniLM-L6-v2 embeddings in persistent ChromaDB (cosine, telemetry off); BM25 rebuilt from chunks.json; SHA-256 incremental ingestion with delete-before-add | Hosted embedding API; re-embed everything each run | No cost, data stays local; fast re-runs; no stale chunks after edits |
