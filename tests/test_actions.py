"""Write-tool tests against the real database. Each test starts from freshly seeded data."""
import pytest

from app.db import fetch_one
from tests.test_access_control import DB_UP

pytestmark = pytest.mark.skipif(not DB_UP, reason="database not running / not seeded")

from app.tools import actions  # noqa: E402
from scripts import seed  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_data():
    seed.main()


def card_status(card_id):
    return fetch_one("SELECT status, daily_limit FROM cards WHERE card_id = %s", (card_id,))


def balance(account_id):
    return float(fetch_one("SELECT balance FROM accounts WHERE account_id = %s", (account_id,))["balance"])


def test_block_is_automatic():
    result = actions.request_action("C1010", "block_card", {"card_id": "K3010"})
    assert result["status"] == "done" and card_status("K3010")["status"] == "blocked"


def test_unblock_waits_for_a_human():
    actions.request_action("C1010", "block_card", {"card_id": "K3010"})
    result = actions.request_action("C1010", "unblock_card", {"card_id": "K3010"})
    assert result["status"] == "pending_approval"
    assert card_status("K3010")["status"] == "blocked"          # nothing changed yet


def test_cannot_touch_another_customers_card():
    result = actions.request_action("C1010", "block_card", {"card_id": "K3002"})   # K3002 belongs to C1002
    assert result["status"] == "invalid" and card_status("K3002")["status"] == "active"


def test_small_refund_is_automatic_and_only_happens_once():
    before = balance("A2005")
    first = actions.request_action("C1005", "refund", {"dispute_id": "D5002"})   # Rs 899
    assert first["status"] == "done" and balance("A2005") == pytest.approx(before + 899)
    second = actions.request_action("C1005", "refund", {"dispute_id": "D5002"})
    assert second["status"] == "invalid" and balance("A2005") == pytest.approx(before + 899)


def test_large_refund_needs_approval_then_runs_once():
    before = balance("A2005")
    pending = actions.request_action("C1005", "refund", {"dispute_id": "D5001"}, session_id="s1")  # Rs 4,500
    assert pending["status"] == "pending_approval" and balance("A2005") == before

    approval = actions.record_decision(pending["approval_id"], True, "manager1", "verified non-delivery")
    assert actions.execute_approved(approval, "manager1")["status"] == "done"
    assert balance("A2005") == pytest.approx(before + 4500)

    assert actions.record_decision(pending["approval_id"], True, "manager1") is None   # can't approve twice


def test_rejected_approval_changes_nothing():
    before = balance("A2005")
    pending = actions.request_action("C1005", "refund", {"dispute_id": "D5001"})
    decided = actions.record_decision(pending["approval_id"], False, "manager1", "no evidence")
    assert decided["status"] == "rejected" and balance("A2005") == before
    assert actions.list_approvals("rejected")[0]["approval_id"] == decided["approval_id"]


def test_raise_limit_rules():
    assert actions.request_action("C1008", "raise_limit", {"card_id": "K3008", "new_limit": 80000})["status"] == "denied"  # KYC pending
    assert actions.request_action("C1010", "raise_limit", {"card_id": "K3010", "new_limit": 999999})["status"] == "invalid"
    assert actions.request_action("C1010", "raise_limit", {"card_id": "K3010", "new_limit": 80000})["status"] == "pending_approval"


def test_unknown_action_is_rejected():
    assert actions.request_action("C1010", "wire_all_funds", {})["status"] == "invalid"