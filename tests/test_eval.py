"""The scoring maths is tested on hand-made rows, so we know exactly what each metric should be."""
from scripts.run_eval import evaluate, load_questions


def cand(doc_id, score):
    return {"doc_id": doc_id, "score": score}


ROWS = [
    # answerable, right doc ranked 1st with a high score
    {"answerable": True, "expect_doc": "fees", "candidates": [cand("fees", 3.0), cand("cards", -2.0)]},
    # answerable, right doc only 2nd, and with a low score
    {"answerable": True, "expect_doc": "kyc", "candidates": [cand("cards", -0.5), cand("kyc", -2.0)]},
    # unanswerable, best candidate is weak
    {"answerable": False, "expect_doc": None, "candidates": [cand("fees", -7.0)]},
]


def test_recall_ignores_the_threshold():
    m = evaluate(ROWS, threshold=0.0)
    assert m["recall@1"] == 0.5 and m["recall@3"] == 1.0


def test_strict_threshold_refuses_more():
    m = evaluate(ROWS, threshold=0.0)
    assert m["answered_correctly"] == 0.5 and m["refused_correctly"] == 1.0


def test_loose_threshold_answers_more_but_stops_refusing():
    m = evaluate(ROWS, threshold=-8.0)
    assert m["answered_correctly"] == 1.0 and m["refused_correctly"] == 0.0


def test_questions_file_is_well_formed():
    questions = load_questions()
    assert len(questions) >= 11
    for q in questions:
        assert q["q"] and isinstance(q["answerable"], bool)
        assert (q["expect_doc"] is None) == (not q["answerable"])