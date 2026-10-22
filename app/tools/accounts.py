"""
LESSON 6 - Read-only account tools

Purpose: Functions like get_accounts(customer_id), get_transactions(...). Every query is filtered by the logged-in customer_id, so the AI can't read another customer's data.
You will learn: SQL SELECT/JOIN, least privilege

TODO: fill this in during Lesson 6.
"""
"""Read-only data tools.

SECURITY RULE: customer_id is passed in by the API layer from the authenticated caller
(app.security.auth.current_customer), NEVER taken from text the AI wrote.
Every query filters on it, so a tool can only ever see the caller's own data.
"""
from app.db import fetch_all, fetch_one
from app.security.pii import display_card


def get_accounts(customer_id: str) -> list[dict]:
    return fetch_all(
        "SELECT account_id, type, balance, status, daily_limit FROM accounts WHERE customer_id = %s",
        (customer_id,))


def get_transactions(customer_id: str, limit: int = 10) -> list[dict]:
    limit = max(1, min(int(limit), 50))
    return fetch_all(
        """SELECT t.txn_id, t.amount, t.merchant, t.channel, t.status, t.city, t.txn_ts
           FROM transactions t
           JOIN accounts a ON a.account_id = t.account_id
           WHERE a.customer_id = %s
           ORDER BY t.txn_ts DESC
           LIMIT %s""",
        (customer_id, limit))


def get_recent_transactions_for_fraud(customer_id: str, days: int = 30) -> list[dict]:
    return fetch_all(
        """SELECT t.txn_id, t.amount, t.city, t.txn_ts
           FROM transactions t
           JOIN accounts a ON a.account_id = t.account_id
           WHERE a.customer_id = %s AND t.txn_ts > NOW() - make_interval(days => %s)""",
        (customer_id, days))


def get_card_status(customer_id: str) -> list[dict]:
    rows = fetch_all(
        "SELECT card_id, last4, status, daily_limit FROM cards WHERE customer_id = %s",
        (customer_id,))
    return [{**row, "display": display_card(row["last4"])} for row in rows]


def get_customer_profile(customer_id: str) -> dict | None:
    return fetch_one(
        "SELECT customer_id, kyc_status, risk_tier, home_city FROM customers WHERE customer_id = %s",
        (customer_id,))


def get_open_disputes(customer_id: str) -> list[dict]:
    return fetch_all(
        """SELECT dispute_id, txn_id, reason, status, sla_deadline
           FROM disputes WHERE customer_id = %s AND status = 'open'""",
        (customer_id,))