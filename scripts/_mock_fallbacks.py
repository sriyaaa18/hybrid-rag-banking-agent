"""Simplified stand-ins used by mock_api.py ONLY until you write the real versions.
You do NOT need to read or edit this file. Don't copy from it: your lessons build better versions."""
import re
from dataclasses import dataclass
from datetime import datetime


def display_card(last4):
    return f"XXXX-XXXX-XXXX-{last4}"


class _Masked:
    def __init__(self, text):
        self.text = text


def mask_pii(text):
    n = {"c": 0, "p": 0}

    def card(m):
        n["c"] += 1
        return f"<CARD_{n['c']}>"

    def phone(m):
        n["p"] += 1
        return f"<PHONE_{n['p']}>"

    text = re.sub(r"\b\d(?:[ -]?\d){12,18}\b", card, text)
    text = re.sub(r"(?<!\d)[6-9]\d{9}(?!\d)", phone, text)
    return _Masked(text)


@dataclass
class _Decision:
    mode: str
    reason: str


def decide(action, params=None, fraud_level="low", kyc_status="verified"):
    amount = float((params or {}).get("amount", 0))
    if action == "block_card":
        return _Decision("auto", "blocking fails safe")
    if action == "unblock_card":
        return _Decision("approval", "unblocking needs review")
    if action == "refund":
        if fraud_level != "low" or amount > 1000:
            return _Decision("approval", "refund above 1000 or fraud signals")
        return _Decision("auto", "small refund")
    return _Decision("deny", "unknown action")


def _ts(v):
    return v if isinstance(v, datetime) else datetime.fromisoformat(v)


def assess(txns):
    txns = sorted(txns, key=lambda t: _ts(t["txn_ts"]))
    signals = []
    for a, b in zip(txns, txns[1:]):
        gap = (_ts(b["txn_ts"]) - _ts(a["txn_ts"])).total_seconds()
        if a["city"] != b["city"] and gap < 3600:
            signals.append({"rule": "impossible_travel", "detail": f"{a['city']} -> {b['city']} in {gap/60:.0f} min",
                            "txn_ids": [a["txn_id"], b["txn_id"]]})
        if float(a["amount"]) <= 10 and float(b["amount"]) >= 5000 and gap < 600:
            signals.append({"rule": "test_then_large", "detail": "small test charge then large one",
                            "txn_ids": [a["txn_id"], b["txn_id"]]})
    big = [t for t in txns if float(t["amount"]) >= 50000]
    signals += [{"rule": "amount_anomaly", "detail": f"Unusually large amount {float(t['amount']):.0f}",
                 "txn_ids": [t["txn_id"]]} for t in big]
    for i in range(len(txns) - 4):
        if (_ts(txns[i + 4]["txn_ts"]) - _ts(txns[i]["txn_ts"])).total_seconds() <= 120:
            signals.append({"rule": "velocity", "detail": "5+ transactions within 2 minutes",
                            "txn_ids": [t["txn_id"] for t in txns[i:i + 5]]})
            break
    score = min(100, 40 * len({s["rule"] for s in signals}))
    return {"score": score, "level": "high" if score >= 70 else "medium" if score >= 35 else "low", "signals": signals}
