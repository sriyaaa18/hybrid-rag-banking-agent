"""Retriever tests with fake models: fast, offline, and they test the real pipeline logic."""
import pytest

from app.config import settings
from app.rag import ingest as ingest_module
from app.rag import retriever
from tests.test_ingest import fake_embed


def fake_rerank(query, texts):
    """Score = number of words the text shares with the question, minus 1."""
    q = set(ingest_module.tokenize(query))
    return [len(q & set(ingest_module.tokenize(t))) - 1.0 for t in texts]


@pytest.fixture
def index(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "disputes.md").write_text(
        "# Disputes\n\n## Dispute Window\nUPI disputes must be raised within 30 days.\n\n"
        "## Failed Transactions\nFailed transactions are reversed within 5 working days.")
    (docs / "fees.md").write_text("# Fees\n\n## ATM Usage\nFive free ATM transactions per month, then Rs 21.")
    monkeypatch.setattr(settings, "docs_dir", str(docs))
    monkeypatch.setattr(settings, "chroma_dir", str(tmp_path / "chroma"))
    monkeypatch.setattr(ingest_module, "embed", fake_embed)
    monkeypatch.setattr(retriever, "embed", fake_embed)
    monkeypatch.setattr(retriever, "rerank_scores", fake_rerank)
    ingest_module.ingest()
    return docs


def test_finds_the_right_chunk_first(index):
    results = retriever.hybrid_retrieve("UPI dispute window days", threshold=0)
    assert results[0]["chunk_uid"] == "disputes_chunk_0"
    assert results[0]["heading"] == "Dispute Window" and "score" in results[0]


def test_unrelated_question_returns_nothing(index):
    assert retriever.hybrid_retrieve("home loan interest rate", threshold=0) == []


def test_empty_question_returns_nothing(index):
    assert retriever.hybrid_retrieve("   ", threshold=0) == []


def test_top_n_and_size_limits(index):
    assert len(retriever.hybrid_retrieve("transactions disputes fees days", threshold=-5, top_n=2)) == 2
    assert retriever.hybrid_retrieve("transactions", threshold=-5, max_chars=10) == []


def test_results_are_sorted_best_first(index):
    scores = [r["score"] for r in retriever.hybrid_retrieve("ATM transactions per month", threshold=-5)]
    assert scores == sorted(scores, reverse=True)


def test_keyword_index_refreshes_after_reingest(index):
    (index / "fees.md").write_text("# Fees\n\n## Lockers\nLocker rent is Rs 2000 per year.")
    ingest_module.ingest()
    assert retriever.hybrid_retrieve("locker rent", threshold=0)[0]["heading"] == "Lockers"