"""These tests need the database running and seeded (docker compose up -d postgres; python -m scripts.seed).
If the database isn't reachable, they are skipped instead of failing."""
import psycopg
import pytest
from fastapi import HTTPException

from app.config import settings
from app.db import fetch_one


def _database_is_ready() -> bool:
    """Quick check (2-second timeout) that Postgres is up and seeded."""
    try:
        with psycopg.connect(settings.database_url, connect_timeout=2) as conn:
            return conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] > 0
    except Exception:
        return False


DB_UP = _database_is_ready()

pytestmark = pytest.mark.skipif(not DB_UP, reason="database not running / not seeded")

from app.fraud.rules import assess  # noqa: E402
from app.security.audit import log_event, recent_events  # noqa: E402
from app.security.auth import current_customer  # noqa: E402
from app.tools import accounts  # noqa: E402


def test_tools_only_return_the_callers_own_data():
    my_accounts = {a["account_id"] for a in accounts.get_accounts("C1001")}
    assert my_accounts == {"A2001"}
    for txn in accounts.get_transactions("C1001", limit=50):
        owner = fetch_one(
            "SELECT a.customer_id FROM transactions t JOIN accounts a ON a.account_id = t.account_id WHERE t.txn_id = %s",
            (txn["txn_id"],))
        assert owner["customer_id"] == "C1001"


def test_injection_attempt_returns_nothing():
    assert accounts.get_accounts("C1001' OR '1'='1") == []


def test_transaction_limit_is_capped():
    assert len(accounts.get_transactions("C1001", limit=10_000)) <= 50


def test_card_display_never_shows_full_number():
    for card in accounts.get_card_status("C1001"):
        assert card["display"].startswith("XXXX-XXXX-XXXX-")


def test_auth_rejects_missing_malformed_and_unknown_ids():
    for bad in (None, "", "1001", "C1001; DROP TABLE customers", "C9999"):
        with pytest.raises(HTTPException) as err:
            current_customer(bad)
        assert err.value.status_code == 401
    assert current_customer("C1001") == "C1001"


def test_audit_log_masks_pii():
    log_event("user", "message", {"text": "my card 4111 1111 1111 1111"}, "test-session", "C1001")
    latest = recent_events(limit=1)[0]
    assert "4111" not in str(latest["details"]) and "<CARD_1>" in str(latest["details"])


def test_planted_fraud_is_detected_from_the_database():
    for cid in ("C1001", "C1002", "C1003", "C1004"):
        assert assess(accounts.get_recent_transactions_for_fraud(cid))["level"] != "low", cid
    assert assess(accounts.get_recent_transactions_for_fraud("C1010"))["level"] == "low"