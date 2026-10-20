# Frontend (React + Vite)

Ready-made UI for the bank support agent. You don't need to edit anything here.

## Run it
Needs Node.js 18+ (https://nodejs.org, LTS version).

```bash
# terminal 1, project root: start a backend on port 8000
uvicorn scripts.mock_api:app --port 8000        # fake backend (no DB / no LLM) OR
uvicorn app.api.main:app --reload --port 8000   # the real one, once built

# terminal 2
cd frontend
npm install        # first time only
npm run dev        # open http://localhost:5173
```

The dev server forwards `/api/*` and `/health` to `localhost:8000`, so no CORS setup is needed.

## Screens
- **Chat**: demo-flow buttons, citations, fraud badge, a "sent to AI as" line showing PII masking, and an approval status card
- **My account**: balance, cards, fraud signals, and transactions (flagged ones in red)
- **Approvals** (staff): pending refunds/unblocks with Approve / Reject and a note
- **Audit log** (staff): every event, with access_denied highlighted

## API contract the real backend must implement
Customer endpoints send header `X-Customer-Id`. Staff endpoints send `X-Staff-Id: manager1`.

| Method & path | Request | Response |
|---|---|---|
| GET `/health` | | `{status}` |
| GET `/api/v1/accounts` | | `{customer_id, accounts[], cards[{card_id,last4,status,display}]}` (already exists) |
| GET `/api/v1/transactions?limit=25` | | `{transactions[]}` (already exists) |
| GET `/api/v1/fraud-check` | | `{score, level, signals[{rule,detail,txn_ids}]}` (already exists) |
| POST `/api/v1/agent/chat` | `{session_id, message}` | `{session_id, masked_input, answer, citations[{doc_id,heading}], route[], fraud{score,level}\|null, status:"done"\|"awaiting_approval", approval{approval_id,action,params,reason}\|null, blocked:bool}` |
| GET `/api/v1/agent/approvals?status=pending` | | `{approvals[ rows of the approvals table ]}` |
| POST `/api/v1/agent/approvals/{id}` | `{approved, note}` | `{status, answer}` (resumes the paused LangGraph run) |
| GET `/api/v1/audit?limit=100&customer_id=` | | `{events[ rows of audit_log ]}` |

All fields except `answer` are optional, so the UI keeps working while the backend is half-built.

## Files
```
src/api.js              every backend call (the only file that knows URLs)
src/App.jsx             top bar, customer picker, tabs, shared state
src/components/Chat.jsx       chat screen
src/components/Account.jsx    account + fraud + transactions
src/components/Approvals.jsx  staff approval queue
src/components/Audit.jsx      audit log table
src/components/FraudBadge.jsx coloured risk label
src/styles.css          all styling (light + dark mode)
```
