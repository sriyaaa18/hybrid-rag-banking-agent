# Start here

Every code file in this project is **empty on purpose**. Each one has a short note at the top
saying which lesson it belongs to and what it does. You fill them in one lesson at a time.

Already complete (you don't write these):
- `frontend/`: the React UI
- `scripts/mock_api.py` and `scripts/_mock_fallbacks.py`: a fake backend so the UI works today
- `data/documents/`: the bank policy documents the AI will search
- `eval/questions.jsonl`: test questions for measuring the AI

## See the UI working right now
```
pip install fastapi "uvicorn[standard]"
uvicorn scripts.mock_api:app --port 8000          # terminal 1 (project folder)
cd frontend && npm install && npm run dev         # terminal 2 -> http://localhost:5173
```
http://localhost:8000/health shows `using_your_code`. Each entry flips to `true` as you finish Lessons 1-3.

## Lessons (tick them off as you go)

**Part A: Python foundations (no database, no AI)**
- [ ] 0  Setup: `requirements.txt`, `.env.example`, `app/config.py`
- [ ] 1  Fraud rules: `app/fraud/rules.py`, `tests/test_fraud.py`
- [ ] 2  PII masking: `app/security/pii.py`, `tests/test_pii.py`
- [ ] 3  Approval policy: `app/agents/approval_policy.py`, `tests/test_policy.py`

**Part B: Database and API**
- [ ] 4  Tables and Docker: `db/schema.sql`, `docker-compose.yml`
- [ ] 5  DB helper and fake data: `app/db.py`, `scripts/seed.py`
- [ ] 6  Security and read tools: `app/security/auth.py`, `app/security/audit.py`, `app/tools/accounts.py`
- [ ] 7  FastAPI: `app/api/main.py` (read endpoints). The "My account" tab now runs on YOUR backend

**Part C: RAG (AI that answers from documents)**
- [ ] 8  Chunking and fusion: `app/rag/chunker.py`, `app/rag/fusion.py`, `tests/test_rag_utils.py`
- [ ] 9  Ingestion: `app/rag/ingest.py`
- [ ] 10 Hybrid retrieval: `app/rag/retriever.py`
- [ ] 11 Grounded answers: `app/rag/answer.py`
- [ ] 12 Evaluation: `scripts/run_eval.py`

**Part D: Agents and human approval**
- [ ] 13 Write tools: `app/tools/actions.py`
- [ ] 14 LangGraph agent: `app/agents/graph.py`
- [ ] 15 Chat, approval and audit endpoints: `app/api/main.py` (part 2). The whole UI now runs on YOUR backend
- [ ] 16 Flow and attack tests: `tests/test_flows.py`, `tests/test_redteam.py`

**Part E: Ship it**
- [ ] 17 `Dockerfile`, `Makefile`, final `README.md`, record a demo

After each lesson, write one line in `DECISIONS.md`: what you decided, and why. Interviewers love this.

`__init__.py` files stay empty. They tell Python that a folder is a package.
