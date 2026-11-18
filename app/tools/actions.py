"""
LESSON 13 - Write tools

Purpose: block_card, unblock_card, refund, raise_limit. They only run after approval_policy says yes, and every call is audited.
You will learn: UPDATE/INSERT, idempotency

TODO: fill this in during Lesson 13.
"""
"""Write tools: actions that CHANGE data.

Nothing here runs without passing Lesson 3's approval policy:
  request_action()   -> checks fraud + KYC, asks decide(), then executes, queues for a human, or refuses
  execute_approved() -> runs a queued action ONLY after a human approved it
Every function takes customer_id from the authenticated caller and checks ownership in SQL.
"""
import json

from app.agents.approval_policy import decide
from app.db import fetch_all, fetch_one, get_pool
from app.fraud.rules import assess
from app.security.audit import log_event
from app.tools.accounts import get_customer_profile, get_recent_transactions_for_fraud

MAX_CARD_LIMIT = 200_000


class ActionError(Exception):
    """A request that can't be carried out (wrong card, closed dispute, bad amount...)."""


# ---------- the actions themselves (each one is a single database transaction) ----------

def _set_card_status(customer_id: str, card_id: str, status: str) -> dict:
    with get_pool().connection() as conn:
        cur = conn.execute(
            "UPDATE cards SET status = %s WHERE card_id = %s AND customer_id = %s",
            (status, card_id, customer_id))
        if cur.rowcount != 1:
            raise ActionError("card not found for this customer")
    return {"card_id": card_id, "status": status}


def _refund(customer_id: str, dispute_id: str) -> dict:
    with get_pool().connection() as conn:
        row = conn.execute(
            """UPDATE disputes SET status = 'resolved'
               WHERE dispute_id = %s AND customer_id = %s AND status = 'open'
               RETURNING txn_id""",
            (dispute_id, customer_id)).fetchone()
        if row is None:
            raise ActionError("no open dispute with that id for this customer")
        amount, account_id = conn.execute(
            "SELECT amount, account_id FROM transactions WHERE txn_id = %s", (row[0],)).fetchone()
        conn.execute("UPDATE accounts SET balance = balance + %s WHERE account_id = %s",
                     (amount, account_id))
    return {"dispute_id": dispute_id, "refunded": float(amount), "account_id": account_id}


def _raise_limit(customer_id: str, card_id: str, new_limit: float) -> dict:
    with get_pool().connection() as conn:
        cur = conn.execute(
            """UPDATE cards SET daily_limit = %s
               WHERE card_id = %s AND customer_id = %s AND daily_limit < %s""",
            (new_limit, card_id, customer_id, new_limit))
        if cur.rowcount != 1:
            raise ActionError("card not found, or the new limit is not higher than the current one")
    return {"card_id": card_id, "daily_limit": new_limit}


def execute(customer_id: str, action: str, params: dict) -> dict:
    """Carry out an action. PRIVATE: only request_action (auto) and execute_approved call this."""
    if action == "block_card":
        return _set_card_status(customer_id, params["card_id"], "blocked")
    if action == "unblock_card":
        return _set_card_status(customer_id, params["card_id"], "active")
    if action == "refund":
        return _refund(customer_id, params["dispute_id"])
    if action == "raise_limit":
        return _raise_limit(customer_id, params["card_id"], params["new_limit"])
    raise ActionError(f"unknown action '{action}'")


# ---------- checking a request before anything happens ----------

def validate(customer_id: str, action: str, params: dict) -> dict:
    """Check the request makes sense and belongs to this customer. Returns clean params."""
    if action in ("block_card", "unblock_card", "raise_limit"):
        card = fetch_one("SELECT card_id, daily_limit FROM cards WHERE card_id = %s AND customer_id = %s",
                         (params.get("card_id"), customer_id))
        if not card:
            raise ActionError("card not found for this customer")
        clean = {"card_id": card["card_id"]}
        if action == "raise_limit":
            new_limit = float(params.get("new_limit", 0))
            if not float(card["daily_limit"]) < new_limit <= MAX_CARD_LIMIT:
                raise ActionError(f"new limit must be above the current limit and at most {MAX_CARD_LIMIT}")
            clean["new_limit"] = new_limit
        return clean
    if action == "refund":
        dispute = fetch_one(
            """SELECT d.dispute_id, t.amount FROM disputes d JOIN transactions t ON t.txn_id = d.txn_id
               WHERE d.dispute_id = %s AND d.customer_id = %s AND d.status = 'open'""",
            (params.get("dispute_id"), customer_id))
        if not dispute:
            raise ActionError("no open dispute with that id for this customer")
        return {"dispute_id": dispute["dispute_id"], "amount": float(dispute["amount"])}
    raise ActionError(f"unknown action '{action}'")


# ---------- the front door: policy decides, then execute / queue / refuse ----------

def request_action(customer_id: str, action: str, params: dict, session_id: str | None = None) -> dict:
    try:
        clean = validate(customer_id, action, params)
    except ActionError as err:
        log_event("worker:action", "action_invalid", {"action": action, "error": str(err)}, session_id, customer_id)
        return {"status": "invalid", "action": action, "reason": str(err)}

    fraud = assess(get_recent_transactions_for_fraud(customer_id))
    profile = get_customer_profile(customer_id) or {}
    decision = decide(action, clean, fraud_level=fraud["level"], kyc_status=profile.get("kyc_status", "unknown"))
    details = {"action": action, "params": clean, "reason": decision.reason, "fraud_level": fraud["level"]}

    if decision.mode == "deny":
        log_event("worker:action", "action_denied", details, session_id, customer_id)
        return {"status": "denied", "action": action, "reason": decision.reason}

    if decision.mode == "auto":
        result = execute(customer_id, action, clean)
        log_event("worker:action", "action_executed", {**details, "result": result}, session_id, customer_id)
        return {"status": "done", "action": action, "reason": decision.reason, "result": result}

    approval_id = create_approval(session_id or "no-session", customer_id, action, clean, decision.reason)
    log_event("worker:action", "approval_requested", {**details, "approval_id": approval_id}, session_id, customer_id)
    return {"status": "pending_approval", "action": action, "reason": decision.reason,
            "approval_id": approval_id, "params": clean}


# ---------- the approval queue (the Approvals tab in the frontend) ----------

def create_approval(thread_id: str, customer_id: str, action: str, params: dict, reason: str) -> str:
    row = fetch_one(
        """INSERT INTO approvals (thread_id, customer_id, action, params, reason)
           VALUES (%s, %s, %s, %s, %s) RETURNING approval_id""",
        (thread_id, customer_id, action, json.dumps(params), reason))
    return str(row["approval_id"])


def list_approvals(status: str = "pending") -> list[dict]:
    return fetch_all(
        """SELECT approval_id, thread_id, customer_id, action, params, reason, status,
                  requested_at, decided_at, decided_by, note
           FROM approvals WHERE status = %s ORDER BY requested_at DESC LIMIT 100""",
        (status,))


def record_decision(approval_id: str, approved: bool, staff_id: str, note: str = "") -> dict | None:
    """Mark a PENDING approval as approved/rejected. Returns None if it was already decided."""
    return fetch_one(
        """UPDATE approvals
           SET status = %s, decided_at = NOW(), decided_by = %s, note = %s
           WHERE approval_id = %s AND status = 'pending'
           RETURNING approval_id, thread_id, customer_id, action, params, status""",
        ("approved" if approved else "rejected", staff_id, note or None, approval_id))


def execute_approved(approval: dict, staff_id: str) -> dict:
    """Run an action a human approved. Re-validates first: things may have changed while it waited."""
    customer_id, action, params = approval["customer_id"], approval["action"], approval["params"]
    try:
        clean = validate(customer_id, action, params)
        result = execute(customer_id, action, clean)
    except ActionError as err:
        log_event(f"human:{staff_id}", "approved_action_failed",
                  {"approval_id": str(approval["approval_id"]), "error": str(err)}, approval["thread_id"], customer_id)
        return {"status": "failed", "action": action, "reason": str(err)}
    log_event(f"human:{staff_id}", "action_executed",
              {"approval_id": str(approval["approval_id"]), "action": action, "result": result},
              approval["thread_id"], customer_id)
    return {"status": "done", "action": action, "result": result}