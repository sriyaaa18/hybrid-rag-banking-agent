"""Answer tests: fake retrieval + fake LLM, so we can test every path without an API key."""
import pytest

from app.rag import answer

PASSAGES = [
    {"chunk_uid": "dispute_policy_chunk_1", "doc_id": "dispute_policy", "heading": "Dispute Window",
     "text": "UPI disputes must be raised within 30 days.", "score": 2.5},
    {"chunk_uid": "fee_schedule_chunk_1", "doc_id": "fee_schedule", "heading": "ATM Usage",
     "text": "Five free ATM transactions per month, then Rs 21.", "score": -0.3},
]


@pytest.fixture
def fake(monkeypatch):
    """Record what the LLM was sent, and let each test choose the LLM's reply."""
    state = {"passages": PASSAGES, "reply": "", "sent": None}
    monkeypatch.setattr(answer, "hybrid_retrieve", lambda q: state["passages"])

    def fake_llm(messages):
        state["sent"] = messages
        return state["reply"]

    monkeypatch.setattr(answer, "call_llm", fake_llm)
    return state


def test_good_answer_keeps_valid_citations(fake):
    fake["reply"] = "UPI disputes must be raised within 30 days [1]."
    result = answer.answer_question("UPI dispute window?")
    assert not result["refused"]
    assert [c["heading"] for c in result["citations"]] == ["Dispute Window"]


def test_no_passages_means_refusal_without_calling_the_llm(fake):
    fake["passages"] = []
    result = answer.answer_question("What is the home loan rate?")
    assert result["refused"] and result["reason"] == "no_relevant_passages"
    assert fake["sent"] is None


def test_model_saying_not_found_is_a_refusal(fake):
    fake["reply"] = "NOT_IN_DOCUMENTS"
    assert answer.answer_question("Something odd?")["reason"] == "model_said_not_in_documents"


def test_answer_without_citations_is_rejected(fake):
    fake["reply"] = "The home loan rate is 8.5%."          # a hallucination with no source
    assert answer.answer_question("loan?")["reason"] == "answer_had_no_valid_citations"


def test_made_up_citation_numbers_are_ignored(fake):
    fake["reply"] = "Something [7]."                       # only 2 passages were sent
    assert answer.answer_question("x?")["refused"]


def test_empty_reply_is_a_refusal(fake):
    fake["reply"] = "   "
    assert answer.answer_question("x?")["reason"] == "empty_reply"


def test_pii_is_masked_before_reaching_the_llm(fake):
    fake["reply"] = "Disputes must be raised within 30 days [1]."
    answer.answer_question("My card 4111 1111 1111 1111 was charged twice, dispute window?")
    sent_text = str(fake["sent"])
    assert "4111" not in sent_text and "<CARD_1>" in sent_text


def test_prompt_numbers_passages_and_sets_rules(fake):
    fake["reply"] = "Five free ATM transactions [2]."
    answer.answer_question("ATM fee?")
    system, user = fake["sent"]
    assert system["role"] == "system" and "ONLY" in system["content"]
    assert "[1] (dispute_policy > Dispute Window)" in user["content"]
    assert "[2] (fee_schedule > ATM Usage)" in user["content"]