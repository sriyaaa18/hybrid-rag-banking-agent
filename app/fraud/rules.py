"""
LESSON 1 - Deterministic fraud rules

Purpose: Looks at a customer's transactions and flags 4 patterns: velocity burst, impossible travel, tiny test charge then big charge, unusually large amount. Returns a score 0-100 and level low/medium/high. The AI never decides fraud; this code does.
You will learn: lists of dicts, loops, datetime/timedelta, math (haversine distance), functions

TODO: fill this in during Lesson 1.
"""
from datetime import datetime
from math import asin, cos, radians, sin, sqrt
from statistics import mean

# Approximate (latitude, longitude) of cities that appear in our data
CITY_COORDS = {
    "Chennai": (13.08, 80.27), "Mumbai": (19.08, 72.88), "Bengaluru": (12.97, 77.59),
    "Delhi": (28.61, 77.21), "Hyderabad": (17.38, 78.48), "Coimbatore": (11.02, 76.96),
    "Pune": (18.52, 73.86), "Dubai": (25.20, 55.27), "London": (51.51, -0.13), "Singapore": (1.35, 103.82),
}

# How many points each rule adds to the fraud score
WEIGHTS = {"velocity": 40, "amount_anomaly": 35, "impossible_travel": 40, "test_then_large": 35}
def _ts(v) -> datetime:
    """Return v as a datetime, whether it arrived as a datetime or as text."""
    return v if isinstance(v, datetime) else datetime.fromisoformat(v)


def _sorted(txns: list[dict]) -> list[dict]:
    """Oldest transaction first."""
    return sorted(txns, key=lambda t: _ts(t["txn_ts"]))
def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance in km between two (lat, lon) points on Earth."""
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))
def check_velocity(txns: list[dict], window_s: int = 120, threshold: int = 5) -> list[dict]:
    """Rule 1: too many transactions in a short time (card details being abused by a bot)."""
    txns = _sorted(txns)
    for i, t in enumerate(txns):
        start = _ts(t["txn_ts"])
        window = [x for x in txns[i:] if (_ts(x["txn_ts"]) - start).total_seconds() <= window_s]
        if len(window) >= threshold:
            return [{"rule": "velocity",
                     "detail": f"{len(window)} transactions within {window_s}s",
                     "txn_ids": [x["txn_id"] for x in window]}]
    return []
def check_amount_anomaly(txns: list[dict], factor: float = 10.0, min_amount: float = 5000,
                         min_history: int = 5) -> list[dict]:
    """Rule 2: one payment far bigger than this customer's usual spending."""
    txns = _sorted(txns)
    out = []
    for i, t in enumerate(txns):
        if i < min_history:
            continue
        base = mean(float(x["amount"]) for x in txns[:i])
        amount = float(t["amount"])
        if amount >= min_amount and amount > factor * base:
            out.append({"rule": "amount_anomaly",
                        "detail": f"Amount {amount:.0f} is {amount / base:.0f}x the prior average ({base:.0f})",
                        "txn_ids": [t["txn_id"]]})
    return out
def check_impossible_travel(txns: list[dict], max_kmh: float = 900, min_km: float = 100) -> list[dict]:
    """Rule 3: two payments in far-apart cities, closer in time than any flight could manage."""
    txns = _sorted(txns)
    out = []
    for a, b in zip(txns, txns[1:]):
        ca, cb = CITY_COORDS.get(a.get("city")), CITY_COORDS.get(b.get("city"))
        if not ca or not cb or a["city"] == b["city"]:
            continue
        km = haversine_km(ca, cb)
        hours = max((_ts(b["txn_ts"]) - _ts(a["txn_ts"])).total_seconds() / 3600, 1 / 60)
        if km >= min_km and km / hours > max_kmh:
            out.append({"rule": "impossible_travel",
                        "detail": f"{a['city']} -> {b['city']} ({km:.0f} km) in {hours * 60:.0f} min",
                        "txn_ids": [a["txn_id"], b["txn_id"]]})
    return out


def check_test_then_large(txns: list[dict], small: float = 10, large: float = 5000,
                          within_s: int = 600) -> list[dict]:
    """Rule 4: a tiny 'test' charge to see if a stolen card works, then a big one soon after."""
    txns = _sorted(txns)
    out = []
    for i, a in enumerate(txns):
        if float(a["amount"]) > small:
            continue
        for b in txns[i + 1:]:
            if (_ts(b["txn_ts"]) - _ts(a["txn_ts"])).total_seconds() > within_s:
                break
            if float(b["amount"]) >= large:
                out.append({"rule": "test_then_large",
                            "detail": f"Small test charge ({float(a['amount']):.0f}) followed by {float(b['amount']):.0f}",
                            "txn_ids": [a["txn_id"], b["txn_id"]]})
    return out
def assess(txns: list[dict]) -> dict:
    """Run every rule and combine them into one score and level."""
    signals = (check_velocity(txns) + check_amount_anomaly(txns)
               + check_impossible_travel(txns) + check_test_then_large(txns))
    rules_hit = {s["rule"] for s in signals}
    score = min(100, sum(WEIGHTS[r] for r in rules_hit))
    level = "high" if score >= 70 else "medium" if score >= 35 else "low"
    return {"score": score, "level": level, "signals": signals}
