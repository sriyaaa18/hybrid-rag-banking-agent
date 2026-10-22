"""
LESSON 10 - Hybrid retrieval

Purpose: hybrid_retrieve(question): dense search + BM25 -> RRF -> cross-encoder rerank -> drop weak results. Empty result means 'not in the documents' (refuse).
You will learn: vector search, reranking, thresholds

TODO: fill this in during Lesson 10.
"""
"""Hybrid retrieval: meaning search + keyword search -> RRF -> rerank -> threshold."""
import json
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.config import settings
from app.rag.fusion import rrf
from app.rag.ingest import embed, get_collection, tokenize

RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

_reranker = None
_keyword_index = {"source": None, "bm25": None, "chunks": [], "by_uid": {}}


def get_reranker():
    """Load the cross-encoder once (the first call downloads it, ~90 MB)."""
    global _reranker
    if _reranker is None:
        import torch
        from sentence_transformers import CrossEncoder
        # Identity = return raw scores (roughly -11 to +11), never squashed into 0..1
        _reranker = CrossEncoder(RERANK_MODEL, default_activation_function=torch.nn.Identity())
    return _reranker


def rerank_scores(query: str, texts: list[str]) -> list[float]:
    """Score how well each text answers the query. Higher = more relevant."""
    return get_reranker().predict([(query, text) for text in texts]).tolist()


def load_keyword_index() -> dict:
    """Build BM25 from chunks.json; rebuild automatically if ingestion rewrote the file."""
    path = Path(settings.chroma_dir) / "chunks.json"
    if not path.exists():
        return {"bm25": None, "chunks": [], "by_uid": {}}
    source = (str(path), path.stat().st_mtime)      # which file, and when it was last written
    if _keyword_index["source"] != source:
        chunks = json.loads(path.read_text())
        _keyword_index.update(
            source=source,
            chunks=chunks,
            by_uid={c["chunk_uid"]: c for c in chunks},
            bm25=BM25Okapi([tokenize(c["text"]) for c in chunks]) if chunks else None,
        )
    return _keyword_index


def dense_search(query: str, k: int) -> list[str]:
    """Chunk ids ranked by meaning (embeddings in ChromaDB), best first."""
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return []
    result = collection.query(query_embeddings=embed([query]), n_results=min(k, count))
    return result["ids"][0]


def keyword_search(query: str, k: int) -> list[str]:
    """Chunk ids ranked by BM25 keyword score, best first. Chunks sharing no words are dropped."""
    index = load_keyword_index()
    if index["bm25"] is None:
        return []
    scores = index["bm25"].get_scores(tokenize(query))
    ranked = sorted(zip(scores, index["chunks"]), key=lambda pair: pair[0], reverse=True)
    return [chunk["chunk_uid"] for score, chunk in ranked[:k] if score > 0]


def hybrid_retrieve(query: str, k: int = 10, top_n: int = 3,
                    threshold: float | None = None, max_chars: int = 3000) -> list[dict]:
    """Return up to top_n relevant chunks, best first. An EMPTY list means: refuse to answer."""
    query = query.strip()
    if not query:
        return []
    threshold = settings.rerank_threshold if threshold is None else threshold

    # 1. Two independent searches, merged by rank (no duplicates: rrf keys by chunk id)
    fused = rrf([dense_search(query, k), keyword_search(query, k)])[:k]
    by_uid = load_keyword_index()["by_uid"]
    candidates = [by_uid[uid] for uid, _ in fused if uid in by_uid]
    if not candidates:
        return []

    # 2. Rerank: read the question and each candidate TOGETHER for a precise relevance score
    scores = rerank_scores(query, [c["text"] for c in candidates])
    ranked = sorted(zip(scores, candidates), key=lambda pair: pair[0], reverse=True)

    # 3. Keep only confident matches, within the count and size budget
    results, total_chars = [], 0
    for score, chunk in ranked:
        if score < threshold or len(results) == top_n or total_chars + len(chunk["text"]) > max_chars:
            break
        results.append({**chunk, "score": round(float(score), 3)})
        total_chars += len(chunk["text"])
    return results