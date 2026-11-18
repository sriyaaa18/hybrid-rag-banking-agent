"""
LESSON 6 - Audit log writer

Purpose: log_event(...) appends one row to audit_log for every important step, with PII masked first.
You will learn: JSON, append-only logs

TODO: fill this in during Lesson 6.
"""
import json

from app.db import execute, fetch_all
from app.security.pii import mask_pii


def log_event(actor: str, event: str, details: dict,
              session_id: str | None = None, customer_id: str | None = None) -> None:
    """Append one row to audit_log. Details are PII-masked BEFORE they are stored."""
    safe_text = mask_pii(json.dumps(details, default=str, ensure_ascii=False)).text
    execute(
        """INSERT INTO audit_log (session_id, customer_id, actor, event, details)
           VALUES (%s, %s, %s, %s, %s)""",
        (session_id, customer_id, actor, event, safe_text))


def recent_events(limit: int = 100, customer_id: str | None = None) -> list[dict]:
    """Newest events first, optionally for one customer (used by the staff audit screen)."""
    limit = max(1, min(int(limit), 500))
    if customer_id:
        return fetch_all(
            """SELECT id, ts, session_id, customer_id, actor, event, details
               FROM audit_log WHERE customer_id = %s ORDER BY id DESC LIMIT %s""",
            (customer_id, limit))
    return fetch_all(
        """SELECT id, ts, session_id, customer_id, actor, event, details
           FROM audit_log ORDER BY id DESC LIMIT %s""",
        (limit,))