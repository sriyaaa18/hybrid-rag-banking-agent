"""
LESSON 9 - Build the search indexes

Purpose: Reads data/documents, chunks them, turns chunks into embeddings stored in ChromaDB, builds a BM25 keyword index. Skips files that didn't change (SHA-256).
You will learn: embeddings, sentence-transformers, ChromaDB, BM25, hashing

TODO: fill this in during Lesson 9.
"""
"""Build the search indexes from data/documents. Run with:  python -m app.rag.ingest"""
import hashlib
import json
import os
import re
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.rag.chunker import chunk_markdown

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")  # silence a harmless fork warning

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION = "policy_chunks"

_model = None


def get_embedder():
    """Load the embedding model once (the first call downloads it, ~90 MB)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def embed(texts: list[str]) -> list[list[float]]:
    """Turn each text into 384 numbers that capture its meaning."""
    return get_embedder().encode(texts, normalize_embeddings=True).tolist()


def tokenize(text: str) -> list[str]:
    """Lowercase words and numbers, for keyword (BM25) search: 'UPI disputes, Rs 21!' -> ['upi', 'disputes', 'rs', '21']"""
    return re.findall(r"[a-z0-9]+", text.lower())


def get_collection():
    client = chromadb.PersistentClient(path=settings.chroma_dir,
                                       settings=ChromaSettings(anonymized_telemetry=False))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def ingest(force: bool = False) -> dict:
    """Chunk every document, embed the changed ones into ChromaDB, and save all chunks for BM25."""
    out_dir = Path(settings.chroma_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_file = out_dir / "ingest_state.json"
    old_hashes = {} if force or not state_file.exists() else json.loads(state_file.read_text())

    collection = get_collection()
    new_hashes, all_chunks = {}, []
    report = {"embedded": [], "unchanged": [], "removed": []}

    for path in sorted(Path(settings.docs_dir).glob("*.md")):
        doc_id = path.stem
        text = path.read_text(encoding="utf-8")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        new_hashes[doc_id] = digest
        chunks = chunk_markdown(text, doc_id)
        all_chunks.extend(chunks)

        if old_hashes.get(doc_id) == digest:
            report["unchanged"].append(doc_id)
            continue

        collection.delete(where={"doc_id": doc_id})          # drop this doc's old chunks first
        collection.add(
            ids=[c["chunk_uid"] for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[{"doc_id": c["doc_id"], "heading": c["heading"]} for c in chunks],
            embeddings=embed([c["text"] for c in chunks]),
        )
        report["embedded"].append(doc_id)

    for doc_id in sorted(old_hashes.keys() - new_hashes.keys()):   # documents that were deleted
        collection.delete(where={"doc_id": doc_id})
        report["removed"].append(doc_id)

    (out_dir / "chunks.json").write_text(json.dumps(all_chunks, indent=2))
    state_file.write_text(json.dumps(new_hashes, indent=2))
    report["total_chunks"] = collection.count()
    return report


if __name__ == "__main__":
    import sys
    print(ingest(force="--force" in sys.argv))