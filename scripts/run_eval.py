"""
LESSON 12 - Measure RAG quality

Purpose: Runs eval/questions.jsonl through the retriever and prints Recall@K and refusal accuracy.
You will learn: evaluation metrics, JSONL

TODO: fill this in during Lesson 12.
"""
"""Measure the RAG system on eval/questions.jsonl.

Retrieval only (fast, free, no API key):   python -m scripts.run_eval
Also generate full answers with the LLM:   python -m scripts.run_eval --llm
"""
import json
import sys
from pathlib import Path

from app.rag.retriever import hybrid_retrieve

QUESTIONS_FILE = Path("eval/questions.jsonl")
THRESHOLDS = [-3.0, -1.0, 0.0, 1.0]
K = 3


def load_questions(path: Path = QUESTIONS_FILE) -> list[dict]:
    """One JSON object per line (JSONL). Blank lines are skipped."""
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def candidates_for(question: str) -> list[dict]:
    """Up to 10 reranked candidates with refusal switched OFF, so any threshold can be tested afterwards."""
    return hybrid_retrieve(question, top_n=10, threshold=float("-inf"), max_chars=100_000)


def evaluate(rows: list[dict], threshold: float, k: int = K) -> dict:
    """Pure maths, no models: score a list of {answerable, expect_doc, candidates} at one threshold."""
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]

    def docs(candidates):
        return [c["doc_id"] for c in candidates]

    def kept(row):
        return [c for c in row["candidates"] if c["score"] >= threshold][:k]

    def rate(hits, total):
        return round(sum(hits) / len(total), 2) if total else 0.0

    return {
        "threshold": threshold,
        "recall@1": rate([r["expect_doc"] in docs(r["candidates"][:1]) for r in answerable], answerable),
        f"recall@{k}": rate([r["expect_doc"] in docs(r["candidates"][:k]) for r in answerable], answerable),
        "answered_correctly": rate([r["expect_doc"] in docs(kept(r)) for r in answerable], answerable),
        "refused_correctly": rate([not kept(r) for r in unanswerable], unanswerable),
    }


def run_retrieval_eval() -> list[dict]:
    rows = []
    print(f"{'question':58} {'expected':15} {'top result':15} {'score':>7}")
    for q in load_questions():
        candidates = candidates_for(q["q"])
        rows.append({**q, "candidates": candidates})
        top = candidates[0] if candidates else {"doc_id": "-", "score": float("nan")}
        mark = "ok" if top["doc_id"] == q["expect_doc"] else ("--" if not q["answerable"] else "MISS")
        print(f"{q['q'][:57]:58} {str(q['expect_doc']):15} {top['doc_id']:15} {top['score']:7.2f} {mark}")

    print(f"\n{'threshold':>9} {'recall@1':>9} {'recall@3':>9} {'answered_correctly':>19} {'refused_correctly':>18}")
    for t in THRESHOLDS:
        m = evaluate(rows, t)
        print(f"{t:9.1f} {m['recall@1']:9.2f} {m['recall@3']:9.2f} {m['answered_correctly']:19.2f} {m['refused_correctly']:18.2f}")
    return rows


def run_llm_eval() -> None:
    from app.rag.answer import answer_question
    print("\nFull answers (LLM):")
    correct = 0
    questions = load_questions()
    for q in questions:
        result = answer_question(q["q"])
        cited = {c["doc_id"] for c in result["citations"]}
        ok = (not result["refused"] and q["expect_doc"] in cited) if q["answerable"] else result["refused"]
        correct += ok
        print(f"{'ok  ' if ok else 'FAIL'} {q['q'][:60]:61} {result['reason']}")
        if not ok:
            print(f"       -> {result['answer'][:150]}")
    print(f"\nEnd-to-end accuracy: {correct}/{len(questions)}")


if __name__ == "__main__":
    run_retrieval_eval()
    if "--llm" in sys.argv:
        run_llm_eval()