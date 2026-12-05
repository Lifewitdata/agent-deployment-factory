"""Tests for eval: golden questions, the judge, and the gate."""

from factory.eval import generate_questions, judge, run_eval
from factory.rag import build_index


def test_eight_questions_per_pack():
    for pack in ("data/bluebird-travel", "data/harbour-library"):
        questions = generate_questions(pack)
        assert len(questions) == 8
        assert all(q.source_doc.endswith(".md") for q in questions)


def test_judge_scores_a_backed_answer_as_1():
    faith, rel = judge(
        "What does the document say about travel insurance?",
        "Travel insurance is not intended for permanent residence abroad.",
        "Travel insurance is not intended for permanent residence abroad. "
        "Choose an ATOL-protected holiday.",
    )
    assert faith == 1.0
    assert rel > 0


def test_judge_scores_a_fallback_answer_as_0():
    faith, rel = judge("What is the capital of Mars?",
                       "I could not find that in the client documents.",
                       "Some unrelated text about travel.")
    assert faith == 0.0
    assert rel == 0.0


def test_eval_passes_both_packs():
    for pack in ("data/bluebird-travel", "data/harbour-library"):
        index, _ = build_index(pack)
        result = run_eval(index, pack)
        assert result.questions_asked == 8
        assert result.passed is True
        assert result.mean_faithfulness >= 0.60


def test_bluebird_faithfulness_is_10():
    index, _ = build_index("data/bluebird-travel")
    result = run_eval(index, "data/bluebird-travel")
    assert result.mean_faithfulness == 1.0


def test_harbour_faithfulness_is_10():
    index, _ = build_index("data/harbour-library")
    result = run_eval(index, "data/harbour-library")
    assert result.mean_faithfulness == 1.0


def test_gate_fails_when_the_floor_is_impossible():
    index, _ = build_index("data/bluebird-travel")
    result = run_eval(index, "data/bluebird-travel", floor=1.01)
    assert result.passed is False
