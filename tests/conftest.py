"""Shared test helpers. pytest loads this file automatically, so any test file can ask for `api`."""
import json

import pytest


class App:
    """The whole app over HTTP, used the way the React frontend uses it.
    Real database, rules, masking and approvals. Only the LLM and the RAG answer are fake."""

    def __init__(self, http, router):
        self.http = http
        self.router = router         # keyword -> what the fake router LLM replies
        self.llm_saw = []            # every piece of text that would have been sent to the LLM

    def llm_will_say(self, keyword, reply):
        """Make the fake router LLM reply with `reply` (e.g. a hijacked plan) when it sees `keyword`."""
        self.router = {keyword: reply, **self.router}       # put it first so it wins

    def chat(self, customer, message, session="web1"):
        r = self.http.post("/api/v1/agent/chat", headers={"X-Customer-Id": customer},
                           json={"session_id": session, "message": message})
        assert r.status_code == 200, r.text
        return r.json()

    def decide(self, approval_id, approved, note=""):
        return self.http.post(f"/api/v1/agent/approvals/{approval_id}", headers={"X-Staff-Id": "manager1"},
                              json={"approved": approved, "note": note})

    def approvals(self):
        return self.http.get("/api/v1/agent/approvals", headers={"X-Staff-Id": "manager1"}).json()["approvals"]

    def audit(self, customer):
        return self.http.get(f"/api/v1/audit?customer_id={customer}", headers={"X-Staff-Id": "manager1"}).json()["events"]

    def balance(self, account_id):
        """Money stays a Decimal (exact), never a float: 127262.27 + 4500 is 131762.27000000002 in floats."""
        from app.db import fetch_one
        return fetch_one("SELECT balance FROM accounts WHERE account_id = %s", (account_id,))["balance"]

    def card(self, card_id):
        from app.db import fetch_one
        return fetch_one("SELECT status FROM cards WHERE card_id = %s", (card_id,))["status"]


@pytest.fixture
def api(monkeypatch):
    from tests.test_access_control import DB_UP
    if not DB_UP:
        pytest.skip("database not running / not seeded")

    from fastapi.testclient import TestClient
    from langgraph.checkpoint.memory import InMemorySaver

    from app.agents import graph
    from app.api import main
    from scripts import seed
    from tests.test_graph import ROUTER_REPLIES

    seed.main()                                    # every test starts from the same fresh data

    def fake_llm(messages):
        text = messages[-1]["content"]
        app.llm_saw.append(text)
        reply = next((r for k, r in app.router.items() if k in text.lower()), {"route": "other"})
        return reply if isinstance(reply, str) else json.dumps(reply)

    def fake_answer(question, search_query=None):
        app.llm_saw.append(question)
        return {"answer": "UPI disputes must be raised within 30 days [1].",
                "citations": [{"n": 1, "doc_id": "dispute_policy", "heading": "Dispute Window", "text": "..."}]}

    monkeypatch.setattr(graph, "call_llm", fake_llm)
    monkeypatch.setattr(graph, "answer_question", fake_answer)
    monkeypatch.setattr(main, "create_agent", lambda: graph.build_graph(InMemorySaver()))
    with TestClient(main.app, raise_server_exceptions=False) as http:   # a crash shows up as a 500
        app = App(http, dict(ROUTER_REPLIES))
        yield app