"""API tests: send real HTTP requests to the app (no server needed) against the seeded database."""
import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from tests.test_access_control import DB_UP

pytestmark = pytest.mark.skipif(not DB_UP, reason="database not running / not seeded")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def as_customer(cid):
    return {"X-Customer-Id": cid}


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy", "database": "up"}


def test_requests_without_login_are_rejected(client):
    assert client.get("/api/v1/accounts").status_code == 401
    assert client.get("/api/v1/accounts", headers=as_customer("C9999")).status_code == 401


def test_accounts_returns_only_my_data(client):
    body = client.get("/api/v1/accounts", headers=as_customer("C1001")).json()
    assert body["customer_id"] == "C1001"
    assert [a["account_id"] for a in body["accounts"]] == ["A2001"]
    assert body["cards"][0]["display"].startswith("XXXX-XXXX-XXXX-")


def test_transactions_limit(client):
    r = client.get("/api/v1/transactions?limit=5", headers=as_customer("C1001"))
    assert r.status_code == 200 and len(r.json()["transactions"]) == 5
    assert client.get("/api/v1/transactions?limit=abc", headers=as_customer("C1001")).status_code == 422


def test_fraud_check_flags_planted_cases(client):
    assert client.get("/api/v1/fraud-check", headers=as_customer("C1002")).json()["level"] == "high"
    assert client.get("/api/v1/fraud-check", headers=as_customer("C1010")).json()["level"] == "low"


def test_audit_needs_staff_and_records_calls(client):
    assert client.get("/api/v1/audit").status_code == 401
    client.get("/api/v1/fraud-check", headers=as_customer("C1003"))
    events = client.get("/api/v1/audit?limit=5", headers={"X-Staff-Id": "manager1"}).json()["events"]
    assert events[0]["event"] == "fraud_check" and events[0]["customer_id"] == "C1003"