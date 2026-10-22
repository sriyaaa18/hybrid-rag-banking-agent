"""
LESSON 8 - Reciprocal Rank Fusion

Purpose: Merges two ranked result lists (keyword search + meaning search) into one ranking.
You will learn: the RRF formula 1/(k+rank), dict accumulation

TODO: fill this in during Lesson 8.
"""
def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion: merge several ranked lists into one.

    rankings: e.g. [["a", "b", "c"], ["b", "a", "d"]]  (best first in each list)
    returns:  [(id, score), ...] best first. Each list adds 1 / (k + rank) for every id in it.
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)