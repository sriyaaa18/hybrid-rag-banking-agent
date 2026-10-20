# Hybrid RAG Multi-Agent Architecture with Deterministic Fraud Scoring and Tiered Human-in-the-Loop Authorization for PII-Isolated Banking Support

*Learning/portfolio project. Synthetic data only.*

Multi-agent banking support assistant: hybrid RAG over policy documents, access-controlled account tools,
deterministic fraud scoring, PII masking, and tiered human approval with LangGraph.

> Not a real banking system. All data is synthetic.

**New here? Open `START_HERE.md`.**

```
app/security/   PII masking, auth, audit log
app/fraud/      deterministic fraud rules
app/agents/     approval policy, LangGraph agent
app/rag/        chunking, ingestion, hybrid retrieval, grounded answers
app/tools/      account read tools, write actions
app/api/        FastAPI server
db/             database schema
scripts/        seed data, eval, mock backend
tests/          unit, flow and attack tests
frontend/       React UI
data/documents/ policy documents
eval/           evaluation questions
```
