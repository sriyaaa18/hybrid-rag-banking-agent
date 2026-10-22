"""
LESSON 3 - Tiered approval policy

Purpose: One function `decide(action, ...)` that answers: may this action run automatically, does a human have to approve it, or is it denied? e.g. block card = auto, unblock = approval, refund > Rs 1000 = approval.
You will learn: dataclasses, if/elif rules, 'fail-safe' design

TODO: fill this in during Lesson 3.
"""
from dataclasses import dataclass

# Actions that only READ the customer's own data
READ_ACTIONS = {"get_accounts", "get_transactions", "get_card_status", "ask_policy", "fraud_check"}

# Refunds up to this amount can be automatic (if there are no fraud signals)
REFUND_AUTO_LIMIT = 1000.0


@dataclass(frozen=True)
class Decision:
    mode: str    # "auto" | "approval" | "deny"
    reason: str  # always explain why: this goes into the audit log


def decide(action: str, params: dict | None = None, fraud_level: str = "low",
           kyc_status: str = "verified") -> Decision:
    """Decide whether an action may run automatically, needs a human, or is refused."""
    params = params or {}

    if action in READ_ACTIONS:
        return Decision("auto", "read-only action on the caller's own data")

    if action == "block_card":
        return Decision("auto", "blocking fails safe; customer is notified afterwards")

    if action == "unblock_card":
        return Decision("approval", "unblocking could re-enable a compromised card")

    if action == "refund":
        amount = float(params.get("amount", 0))
        if amount <= 0:
            return Decision("deny", "refund amount must be positive")
        if fraud_level != "low":
            return Decision("approval", f"fraud signals present (level={fraud_level})")
        if amount <= REFUND_AUTO_LIMIT:
            return Decision("auto", f"refund <= {REFUND_AUTO_LIMIT:.0f} with no fraud signals")
        return Decision("approval", f"refund above {REFUND_AUTO_LIMIT:.0f}")

    if action == "raise_limit":
        if kyc_status != "verified":
            return Decision("deny", "KYC not verified")
        return Decision("approval", "limit increases always need human review")

    return Decision("deny", f"unknown action '{action}'")