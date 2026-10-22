"""
LESSON 8 - Tests for chunker and fusion

Purpose: Checks chunks keep headings and respect max size, and RRF ranks shared results first.
You will learn: pytest

TODO: fill this in during Lesson 8.
"""
from app.rag.chunker import chunk_markdown
from app.rag.fusion import rrf


# ---------- fusion ----------

def test_rrf_prefers_items_ranked_high_in_both_lists():
    out = rrf([["a", "b", "c"], ["b", "a", "d"]])
    assert {out[0][0], out[1][0]} == {"a", "b"}
    assert out[-1][0] in ("c", "d")


def test_rrf_single_list_keeps_its_order():
    assert [doc for doc, _ in rrf([["x", "y", "z"]])] == ["x", "y", "z"]


def test_rrf_item_in_both_lists_beats_top_of_one_list():
    out = dict(rrf([["only_dense", "both"], ["only_bm25", "both"]]))
    assert out["both"] > out["only_dense"] and out["both"] > out["only_bm25"]


def test_rrf_empty():
    assert rrf([]) == [] and rrf([[], []]) == []


# ---------- chunker ----------

def test_chunker_keeps_headings_and_ids():
    md = "# Title\n\n## One\nalpha\n\nbeta\n\n## Two\ngamma"
    chunks = chunk_markdown(md, "doc")
    assert [c["heading"] for c in chunks] == ["One", "Two"]
    assert chunks[0]["chunk_uid"] == "doc_chunk_0" and chunks[0]["doc_id"] == "doc"
    assert "alpha" in chunks[0]["text"] and "beta" in chunks[0]["text"]


def test_chunker_respects_max_chars():
    md = "## H\n" + "\n\n".join(["x" * 400] * 5)
    chunks = chunk_markdown(md, "d", max_chars=900)
    assert len(chunks) == 3
    assert all(len(c["text"]) <= 900 for c in chunks)


def test_chunker_never_splits_a_paragraph():
    md = "## H\none two three\n\nfour five six"
    texts = [c["text"] for c in chunk_markdown(md, "d", max_chars=15)]
    assert texts == ["one two three", "four five six"]


def test_chunker_skips_empty_sections():
    assert chunk_markdown("# Only a title\n\n## Empty\n\n## Real\ntext", "d")[0]["heading"] == "Real"