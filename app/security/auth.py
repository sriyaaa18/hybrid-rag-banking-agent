"""
LESSON 6 - Who is the caller?

Purpose: Reads the logged-in customer's id from the request. Everything else gets customer_id from HERE, never from the AI.
You will learn: FastAPI dependencies, headers, HTTP 401, authentication vs authorization

TODO: fill this in during Lesson 6.
"""
import re

from fastapi import Header, HTTPException

from app.db import fetch_one

CUSTOMER_ID = re.compile(r"^C\d{4}$")


def current_customer(x_customer_id: str | None = Header(default=None)) -> str:
    """Who is calling? Every request must say, and it must be a real customer.

    DEMO AUTH: trusts the X-Customer-Id header. A real bank would verify a signed login
    token (JWT) here instead. The important property: everything downstream gets the
    customer_id from HERE, never from text the AI wrote.
    """
    if not x_customer_id:
        raise HTTPException(status_code=401, detail="Missing X-Customer-Id header")
    if not CUSTOMER_ID.match(x_customer_id):
        raise HTTPException(status_code=401, detail="Malformed customer id")
    if not fetch_one("SELECT 1 FROM customers WHERE customer_id = %s", (x_customer_id,)):
        raise HTTPException(status_code=401, detail="Unknown customer")
    return x_customer_id


def current_staff(x_staff_id: str | None = Header(default=None)) -> str:
    """Staff screens (approvals, audit log) need a staff identity. Demo auth, same caveat."""
    if not x_staff_id:
        raise HTTPException(status_code=401, detail="Missing X-Staff-Id header")
    return x_staff_id