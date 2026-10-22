"""
LESSON 1 - Tests for fraud rules

Purpose: Builds small fake transaction lists and checks each rule fires (or doesn't) correctly.
You will learn: pytest, assert, writing test data

TODO: fill this in during Lesson 1.
"""
from datetime import datetime, timedelta

from app.fraud.rules import (assess, check_amount_anomaly, check_impossible_travel,
                             check_test_then_large, check_velocity, haversine_km)

T0 = datetime(2026, 1, 1, 12, 0, 0)


def tx(i, amount, secs, city="Chennai"):
    """Build one fake transaction, `secs` seconds after T0."""
    return {"txn_id": f"T{i}", "amount": amount, "txn_ts": T0 + timedelta(seconds=secs), "city": city}


def test_haversine_chennai_to_dubai():
    assert 2900 < haversine_km((13.08, 80.27), (25.20, 55.27)) < 3000


def test_velocity_burst():
    assert check_velocity([tx(i, 499, 15 * i) for i in range(6)])


def test_velocity_spread_out_is_clean():
    assert not check_velocity([tx(i, 499, 3600 * i) for i in range(6)])


def test_amount_anomaly():
    history = [tx(i, 800, 3600 * i) for i in range(8)]
    assert check_amount_anomaly(history + [tx(99, 95000, 3600 * 9)])


def test_normal_amounts_are_clean():
    assert not check_amount_anomaly([tx(i, 800, 3600 * i) for i in range(10)])


def test_impossible_travel():
    assert check_impossible_travel([tx(1, 100, 0, "Chennai"), tx(2, 45000, 1200, "Dubai")])


def test_possible_travel_is_clean():
    assert not check_impossible_travel([tx(1, 100, 0, "Chennai"), tx(2, 100, 86400, "Dubai")])


def test_test_then_large():
    assert check_test_then_large([tx(1, 5, 0), tx(2, 48000, 180)])


def test_order_does_not_matter():
    txns = [tx(2, 48000, 180), tx(1, 5, 0)]  # newest first
    assert check_test_then_large(txns)


def test_assess_levels():
    assert assess([tx(i, 800, 3600 * i) for i in range(10)])["level"] == "low"
    bad = assess([tx(1, 5, 0), tx(2, 48000, 180)])
    assert bad["level"] in ("medium", "high") and bad["signals"]


def test_score_is_capped_at_100():
    burst = [tx(i, 5, i) for i in range(6)] + [tx(9, 48000, 30, "Dubai")]
    assert assess(burst)["score"] <= 100
def test_any_single_signal_is_at_least_medium():
    history = [tx(i, 800, 3600 * i) for i in range(8)]
    result = assess(history + [tx(99, 95000, 3600 * 9)])
    assert result["signals"] and result["level"] != "low"
