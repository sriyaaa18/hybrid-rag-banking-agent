"""
LESSON 3 - Tests for approval policy

Purpose: One test per rule tier, so nobody can weaken the policy by accident.
You will learn: pytest

TODO: fill this in during Lesson 3.
"""
import dataclasses

import pytest

from app.agents.approval_policy import REFUND_AUTO_LIMIT, decide


def test_reads_are_auto():
    for action in ("get_accounts", "get_transactions", "fraud_check", "ask_policy"):
        assert decide(action).mode == "auto"


def test_block_is_auto_but_unblock_needs_approval():
    assert decide("block_card").mode == "auto"
    assert decide("unblock_card").mode == "approval"


def test_refund_tiers():
    assert decide("refund", {"amount": 500}).mode == "auto"
    assert decide("refund", {"amount": 4500}).mode == "approval"


def test_refund_boundary():
    assert decide("refund", {"amount": REFUND_AUTO_LIMIT}).mode == "auto"
    assert decide("refund", {"amount": REFUND_AUTO_LIMIT + 0.01}).mode == "approval"


def test_fraud_signals_force_approval_even_for_small_refunds():
    assert decide("refund", {"amount": 500}, fraud_level="medium").mode == "approval"
    assert decide("refund", {"amount": 500}, fraud_level="high").mode == "approval"


def test_bad_refund_amounts_are_denied():
    assert decide("refund", {"amount": 0}).mode == "deny"
    assert decide("refund", {"amount": -500}).mode == "deny"
    assert decide("refund", {}).mode == "deny"


def test_raise_limit_needs_kyc_and_a_human():
    assert decide("raise_limit", kyc_status="pending").mode == "deny"
    assert decide("raise_limit", kyc_status="expired").mode == "deny"
    assert decide("raise_limit", kyc_status="verified").mode == "approval"


def test_unknown_actions_are_denied():
    assert decide("wire_all_funds").mode == "deny"
    assert decide("").mode == "deny"


def test_every_decision_has_a_reason():
    for action in ("get_accounts", "block_card", "unblock_card", "refund", "raise_limit", "hack"):
        assert decide(action, {"amount": 100}).reason


def test_decision_cannot_be_changed():
    d = decide("unblock_card")
    with pytest.raises(dataclasses.FrozenInstanceError):
        d.mode = "auto"