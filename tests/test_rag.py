"""Tests for the RAG build: index, retrieve, answer with citations."""

from factory.rag import answer, build_index


def test_bluebird_index_chunks():
    _, chunks = build_index("data/bluebird-travel")
    assert chunks == 13


def test_harbour_index_chunks():
    _, chunks = build_index("data/harbour-library")
    assert chunks == 16


def test_answer_cites_the_right_doc():
    index, _ = build_index("data/bluebird-travel")
    result = answer(index, "What does the document say about travel insurance?")
    assert not result.used_fallback
    assert result.citations
    assert result.citations[0].doc == "03-foreign-travel-insurance.md"
    assert "insurance" in result.answer.lower()


def test_answer_from_library_pack():
    index, _ = build_index("data/harbour-library")
    result = answer(index, "What does the document say about libraries?")
    assert not result.used_fallback
    assert result.citations


def test_off_topic_question_falls_back():
    index, _ = build_index("data/bluebird-travel")
    result = answer(index, "What is the quantum flux of Mars?")
    assert result.used_fallback
    assert "could not find" in result.answer.lower()
