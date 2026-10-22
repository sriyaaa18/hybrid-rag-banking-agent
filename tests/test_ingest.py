"""Ingestion tests. They swap the real AI model for a tiny fake one, so they run in a
fraction of a second, need no download, and still test everything else for real."""
import hashlib
import json
from pathlib import Path

import pytest

from app.config import settings
from app.rag import ingest as ingest_module


def fake_embed(texts):
    """Same text -> same 8 numbers. Not meaningful, but deterministic and fast."""
    return [[b / 255 for b in hashlib.sha256(t.encode()).digest()[:8]] for t in texts]


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "fees.md").write_text("# Fees\n\n## ATM\nFive free ATM transactions.\n\n## Cheque\n25 free leaves.")
    (docs / "cards.md").write_text("# Cards\n\n## Blocking\nBlocking is instant.")
    monkeypatch.setattr(settings, "docs_dir", str(docs))
    monkeypatch.setattr(settings, "chroma_dir", str(tmp_path / "chroma"))
    monkeypatch.setattr(ingest_module, "embed", fake_embed)
    return docs


def test_first_run_embeds_everything(workspace):
    report = ingest_module.ingest()
    assert report["embedded"] == ["cards", "fees"] and report["total_chunks"] == 3


def test_second_run_skips_unchanged_documents(workspace):
    ingest_module.ingest()
    report = ingest_module.ingest()
    assert report["embedded"] == [] and report["unchanged"] == ["cards", "fees"]


def test_changed_document_is_re_embedded_without_leftovers(workspace):
    ingest_module.ingest()
    (workspace / "fees.md").write_text("# Fees\n\n## ATM\nThree free ATM transactions.")
    report = ingest_module.ingest()
    assert report["embedded"] == ["fees"] and report["total_chunks"] == 2   # old Cheque chunk gone


def test_deleted_document_is_removed(workspace):
    ingest_module.ingest()
    (workspace / "cards.md").unlink()
    report = ingest_module.ingest()
    assert report["removed"] == ["cards"] and report["total_chunks"] == 2


def test_chunks_file_has_every_chunk_for_bm25(workspace):
    ingest_module.ingest()
    saved = json.loads((Path(settings.chroma_dir) / "chunks.json").read_text())
    assert {c["chunk_uid"] for c in saved} == {"cards_chunk_0", "fees_chunk_0", "fees_chunk_1"}


def test_tokenize():
    assert ingest_module.tokenize("UPI disputes, Rs 21!") == ["upi", "disputes", "rs", "21"]