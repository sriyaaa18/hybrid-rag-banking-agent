"""
LESSON 7 - The web API (FastAPI)

Purpose: Lesson 7: health, accounts, transactions, fraud-check endpoints. Lesson 15: add chat, approvals and audit endpoints the React frontend calls (see frontend/README.md).
You will learn: FastAPI routes, Depends, Pydantic request models, lifespan
"""
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.agents.graph import create_agent, resume_turn, run_turn
from app.db import close_pool, fetch_one, get_pool
from app.fraud.rules import assess
from app.security.audit import log_event, recent_events
from app.security.auth import current_customer, current_staff
from app.security.pii import mask_pii
from app.tools import accounts as tools
from app.tools.actions import list_approvals


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_pool()            # open database connections when the server starts
    app.state.agent = create_agent()   # the LangGraph agent, with conversations saved in Postgres
    yield                 # the server runs while we're paused here
    close_pool()          # close them cleanly when it stops


app = FastAPI(title="Bank Support Agent", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    """Is the server up, and can it reach the database?"""
    try:
        fetch_one("SELECT 1 AS ok")
        database = "up"
    except Exception:
        database = "down"
    return {"status": "healthy", "database": database}


@app.get("/api/v1/accounts")
def accounts(cid: str = Depends(current_customer)):
    log_event("api", "tool_call", {"tool": "get_accounts"}, customer_id=cid)
    return {"customer_id": cid,
            "accounts": tools.get_accounts(cid),
            "cards": tools.get_card_status(cid)}


@app.get("/api/v1/transactions")
def transactions(limit: int = 10, cid: str = Depends(current_customer)):
    log_event("api", "tool_call", {"tool": "get_transactions", "limit": limit}, customer_id=cid)
    return {"transactions": tools.get_transactions(cid, limit)}


@app.get("/api/v1/fraud-check")
def fraud_check(cid: str = Depends(current_customer)):
    result = assess(tools.get_recent_transactions_for_fraud(cid))
    log_event("worker:fraud", "fraud_check",
              {"score": result["score"], "level": result["level"]}, customer_id=cid)
    return result


@app.get("/api/v1/audit")
def audit(limit: int = 100, customer_id: str | None = None, staff: str = Depends(current_staff)):
    return {"events": recent_events(limit, customer_id)}


# ---------- Lesson 15: the agent ----------

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    message: str = Field(min_length=1, max_length=2000)


class DecisionRequest(BaseModel):
    approved: bool
    note: str = Field(default="", max_length=500)


@app.post("/api/v1/agent/chat")
def chat(body: ChatRequest, request: Request, cid: str = Depends(current_customer)):
    reply = run_turn(request.app.state.agent, cid, body.session_id, body.message)
    return {"session_id": body.session_id, **reply}


@app.get("/api/v1/agent/approvals")
def approvals(status: str = "pending", staff: str = Depends(current_staff)):
    if status not in ("pending", "approved", "rejected"):
        raise HTTPException(status_code=422, detail="status must be pending, approved or rejected")
    return {"approvals": list_approvals(status)}


@app.post("/api/v1/agent/approvals/{approval_id}")
def decide_approval(approval_id: str, body: DecisionRequest, request: Request,
                    staff: str = Depends(current_staff)):
    try:
        uuid.UUID(approval_id)                          # approval ids are UUIDs (Lesson 4)
    except ValueError:
        raise HTTPException(status_code=404, detail="approval not found")
    existing = fetch_one("SELECT status FROM approvals WHERE approval_id = %s", (approval_id,))
    if existing is None:
        raise HTTPException(status_code=404, detail="approval not found")
    if existing["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"already {existing['status']}")
    note = mask_pii(body.note).text                     # the note is stored and shown to the customer
    reply = resume_turn(request.app.state.agent, approval_id, body.approved, staff, note)
    if reply is None:                                   # someone else decided a moment ago
        raise HTTPException(status_code=409, detail="already decided")
    return {"status": "approved" if body.approved else "rejected", "answer": reply["answer"]}