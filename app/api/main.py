"""
LESSON 7 - The web API (FastAPI)

Purpose: Lesson 7: health, accounts, transactions, fraud-check endpoints. Lesson 15: add chat, approvals and audit endpoints the React frontend calls (see frontend/README.md).
You will learn: FastAPI routes, Depends, Pydantic request models, lifespan

TODO: fill this in during Lesson 7.
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.db import close_pool, fetch_one, get_pool
from app.fraud.rules import assess
from app.security.audit import log_event, recent_events
from app.security.auth import current_customer, current_staff
from app.tools import accounts as tools


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_pool()            # open database connections when the server starts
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

# Lesson 15 adds: POST /api/v1/agent/chat, GET /api/v1/agent/approvals, POST /api/v1/agent/approvals/{id}