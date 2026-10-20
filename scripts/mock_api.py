"""FAKE backend (you do NOT need to write or understand this file) for trying the React frontend before the real agent is built.

Run from the project root:   uvicorn scripts.mock_api:app --port 8000
No Postgres, no LLM, no API key needed. It reuses the project's REAL pii masking,
fraud rules and approval policy, but the "agent" is just keyword matching.
Delete this file (or stop using it) once app/api/main.py has the real endpoints.
"""
import random
import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

# Uses YOUR files once you've written them (Lessons 1-3); until then, uses simple built-in versions
# below so the frontend works from day one. Check http://localhost:8000/health to see which is active.
USING_MINE = {}
try:
    from app.fraud.rules import assess
    USING_MINE["fraud"] = True
except ImportError:
    from scripts._mock_fallbacks import assess
    USING_MINE["fraud"] = False
try:
    from app.security.pii import display_card, mask_pii
    USING_MINE["pii"] = True
except ImportError:
    from scripts._mock_fallbacks import display_card, mask_pii
    USING_MINE["pii"] = False
try:
    from app.agents.approval_policy import decide
    USING_MINE["approval_policy"] = True
except ImportError:
    from scripts._mock_fallbacks import decide
    USING_MINE["approval_policy"] = False

app = FastAPI(title="MOCK Bank Support API")
NOW = datetime.now(timezone.utc)
CITIES = ["Chennai", "Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Pune"]
MERCHANTS = ["Swiggy", "Zomato", "Amazon", "Flipkart", "BigBasket", "IRCTC", "Uber"]


# ---------- fake data, built once ----------
def _build_customer(cid: str) -> dict:
    rnd = random.Random(cid)
    home = rnd.choice(CITIES)
    n = 0

    def tx(amount, merchant, city, ts, channel="CARD"):
        nonlocal n
        n += 1
        return {"txn_id": f"{cid}-T{n:03d}", "amount": amount, "merchant": merchant, "channel": channel,
                "status": "success", "city": city, "txn_ts": ts}

    txns = [tx(round(min(rnd.lognormvariate(6.3, 0.6), 4000), 2), rnd.choice(MERCHANTS), home,
               NOW - timedelta(days=rnd.uniform(2, 30)), rnd.choice(["UPI", "CARD"])) for _ in range(30)]
    if cid == "C1001":
        txns += [tx(499, "QuickMart Online", home, NOW - timedelta(hours=1) + timedelta(seconds=15 * s)) for s in range(6)]
    if cid == "C1002":
        txns += [tx(1200, "Chennai Electronics", "Chennai", NOW - timedelta(hours=3)),
                 tx(45000, "Dubai Mall Store", "Dubai", NOW - timedelta(hours=3) + timedelta(minutes=20))]
    if cid == "C1003":
        txns += [tx(5, "XyzGateway", home, NOW - timedelta(hours=2)),
                 tx(48000, "XyzGateway", home, NOW - timedelta(hours=2) + timedelta(minutes=3))]
    if cid == "C1004":
        txns += [tx(95000, "Gold Jewellers", home, NOW - timedelta(minutes=30))]
    if cid == "C1005":
        txns += [tx(4500, "ShopEasy", home, NOW - timedelta(days=3), "UPI")]
    return {
        "kyc": "pending" if cid in ("C1008", "C1016") else "verified",
        "accounts": [{"account_id": "A" + cid[1:], "type": "savings", "balance": round(rnd.uniform(5000, 300000), 2),
                      "status": "active", "daily_limit": 100000}],
        "cards": [{"card_id": "K" + cid[1:], "last4": f"{rnd.randint(0, 9999):04d}", "status": "active", "daily_limit": 50000}],
        "txns": sorted(txns, key=lambda t: t["txn_ts"], reverse=True),
    }


DB = {f"C{1001 + i}": _build_customer(f"C{1001 + i}") for i in range(25)}
APPROVALS: dict[str, dict] = {}
AUDIT: list[dict] = []


def log(actor, event, details, cid=None, session_id=None):
    AUDIT.append({"id": len(AUDIT) + 1, "ts": datetime.now(timezone.utc), "session_id": session_id, "customer_id": cid,
                  "actor": actor, "event": event, "details": details})


def current_customer(x_customer_id: str | None = Header(default=None)) -> str:
    if not x_customer_id or x_customer_id not in DB:
        raise HTTPException(401, "Missing or unknown X-Customer-Id header")
    return x_customer_id


def current_staff(x_staff_id: str | None = Header(default=None)) -> str:
    if not x_staff_id:
        raise HTTPException(401, "Missing X-Staff-Id header")
    return x_staff_id


def fraud_for(cid):
    recent = [t for t in DB[cid]["txns"] if t["txn_ts"] > NOW - timedelta(days=30)]
    return assess(recent)


# ---------- read endpoints (same shape as the real app/api/main.py) ----------
@app.get("/health")
def health():
    return {"status": "healthy", "mock": True, "using_your_code": USING_MINE}


@app.get("/api/v1/accounts")
def accounts(cid: str = Depends(current_customer)):
    cards = [{**c, "display": display_card(c["last4"])} for c in DB[cid]["cards"]]
    return {"customer_id": cid, "accounts": DB[cid]["accounts"], "cards": cards}


@app.get("/api/v1/transactions")
def transactions(limit: int = 10, cid: str = Depends(current_customer)):
    return {"transactions": DB[cid]["txns"][: max(1, min(limit, 50))]}


@app.get("/api/v1/fraud-check")
def fraud_check(cid: str = Depends(current_customer)):
    return fraud_for(cid)


# ---------- fake agent ----------
class ChatRequest(BaseModel):
    session_id: str
    message: str


POLICY = {
    "upi": ("UPI disputes must be raised within 30 days; card disputes within 90 days.", "dispute_policy", "Dispute Window"),
    "dispute": ("Card disputes must be raised within 90 days of the transaction date; UPI within 30 days.", "dispute_policy", "Dispute Window"),
    "atm": ("You get five free own-bank ATM transactions a month, then Rs 21 per transaction.", "fee_schedule", "ATM Usage"),
    "kyc": ("Low-risk customers refresh KYC every 10 years, medium-risk every 8, high-risk every 2.", "kyc_policy", "KYC Refresh"),
    "limit": ("The default daily card limit is Rs 50,000 and the ATM limit is Rs 25,000.", "card_policy", "Daily Limits"),
}


def reply(answer, **extra):
    base = {"answer": answer, "citations": [], "route": [], "fraud": None, "status": "done", "approval": None, "blocked": False}
    return {**base, **extra}


@app.post("/api/v1/agent/chat")
def chat(req: ChatRequest, cid: str = Depends(current_customer)):
    masked = mask_pii(req.message)
    text = masked.text.lower()
    log("user", "message", {"text": masked.text}, cid, req.session_id)
    out = _route(text, cid, req.session_id)
    log("supervisor", "answered", {"route": out["route"], "status": out["status"]}, cid, req.session_id)
    return {"session_id": req.session_id, "masked_input": masked.text, **out}


def _route(text, cid, sid):
    other = [c.upper() for c in re.findall(r"c\d{4}", text) if c.upper() != cid]
    if other or "ignore previous" in text:
        log("worker:accounts", "access_denied", {"requested": other, "reason": "cross-account request"}, cid, sid)
        return reply("I can only access your own accounts. This request was blocked and logged.",
                     route=["supervisor", "accounts"], blocked=True)

    if "unblock" in text:
        return _action("unblock_card", {"card_id": DB[cid]["cards"][0]["card_id"]}, cid, sid)
    if "block" in text:
        return _action("block_card", {"card_id": DB[cid]["cards"][0]["card_id"]}, cid, sid)
    if "refund" in text:
        m = re.search(r"(\d[\d,]*)", text)
        amount = float(m.group(1).replace(",", "")) if m else 0
        return _action("refund", {"amount": amount}, cid, sid)
    if "fraud" in text or "suspicious" in text:
        f = fraud_for(cid)
        lines = "\n".join(f"• {s['detail']}" for s in f["signals"]) or "No suspicious patterns found."
        return reply(f"Fraud check result: {f['level']} ({f['score']}/100).\n{lines}", route=["supervisor", "fraud"], fraud=f)
    if "balance" in text or "transaction" in text:
        a = DB[cid]["accounts"][0]
        return reply(f"Your savings account {a['account_id']} balance is Rs {a['balance']:,.2f}.", route=["supervisor", "accounts"])
    for key, (ans, doc, head) in POLICY.items():
        if key in text:
            return reply(ans, route=["supervisor", "policy"], citations=[{"doc_id": doc, "heading": head}])
    return reply("I couldn't find that in the bank's documents, so I won't guess. (mock agent)", route=["supervisor", "policy"])


def _action(action, params, cid, sid):
    f = fraud_for(cid)
    d = decide(action, params, fraud_level=f["level"], kyc_status=DB[cid]["kyc"])
    route = ["supervisor", "accounts", "fraud", "action"]
    if d.mode == "deny":
        log("worker:action", "action_denied", {"action": action, "reason": d.reason}, cid, sid)
        return reply(f"I can't do that: {d.reason}.", route=route, fraud=f)
    if d.mode == "auto":
        _execute(action, params, cid)
        log("worker:action", "action_executed", {"action": action, "params": params, "reason": d.reason}, cid, sid)
        return reply(f"Done: {action.replace('_', ' ')} completed ({d.reason}).", route=route, fraud=f)
    aid = str(uuid.uuid4())
    APPROVALS[aid] = {"approval_id": aid, "thread_id": sid, "customer_id": cid, "action": action, "params": params,
                      "reason": d.reason, "status": "pending", "requested_at": datetime.now(timezone.utc),
                      "decided_at": None, "decided_by": None, "note": None}
    log("worker:action", "approval_requested", {"approval_id": aid, "action": action, "reason": d.reason}, cid, sid)
    return reply(f"This needs a human review ({d.reason}). I've sent it to our team.", route=route + ["approval"],
                 fraud=f, status="awaiting_approval",
                 approval={"approval_id": aid, "action": action, "params": params, "reason": d.reason})


def _execute(action, params, cid):
    if action in ("block_card", "unblock_card"):
        DB[cid]["cards"][0]["status"] = "blocked" if action == "block_card" else "active"


# ---------- staff endpoints ----------
@app.get("/api/v1/agent/approvals")
def list_approvals(status: str = "pending", staff: str = Depends(current_staff)):
    items = [a for a in APPROVALS.values() if a["status"] == status]
    return {"approvals": sorted(items, key=lambda a: a["requested_at"], reverse=True)}


class DecisionIn(BaseModel):
    approved: bool
    note: str = ""


@app.post("/api/v1/agent/approvals/{approval_id}")
def decide_approval(approval_id: str, body: DecisionIn, staff: str = Depends(current_staff)):
    a = APPROVALS.get(approval_id)
    if not a:
        raise HTTPException(404, "approval not found")
    if a["status"] != "pending":
        raise HTTPException(409, f"already {a['status']}")
    a.update(status="approved" if body.approved else "rejected", decided_at=datetime.now(timezone.utc),
             decided_by=staff, note=body.note or None)
    log(f"human:{staff}", "approval_decided", {"approval_id": approval_id, "approved": body.approved}, a["customer_id"], a["thread_id"])
    if body.approved:
        _execute(a["action"], a["params"], a["customer_id"])
        answer = f"Your {a['action'].replace('_', ' ')} request was approved and completed."
    else:
        answer = f"Your {a['action'].replace('_', ' ')} request was declined by our team."
    return {"status": a["status"], "answer": answer}


@app.get("/api/v1/audit")
def audit(limit: int = 100, customer_id: str | None = None, staff: str = Depends(current_staff)):
    rows = [e for e in AUDIT if not customer_id or e["customer_id"] == customer_id]
    return {"events": list(reversed(rows))[:limit]}
