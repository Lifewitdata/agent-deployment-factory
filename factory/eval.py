"""Eval: auto-generate golden questions, judge the answers, enforce a gate.

How it works, in plain words:
1. For each doc in the pack, the factory writes 2 questions from the doc
   itself: one from the doc title, one from the most common topic word in
   that doc. The questions are fixed, so the eval can be re-run and
   compared. No LLM writes the questions.
2. The built agent answers each question from its index.
3. A local grounded judge scores each answer:
   - faithfulness: how many of the answer's sentences are backed by the
     retrieved text (shared content words). An extractive answer scores
     high because every sentence comes from a retrieved chunk.
   - relevance: how many of the question's content words appear in the
     answer.
4. The gate: the run PASSES only if mean faithfulness is at or above the
   floor (default 0.60). Below the floor, the factory loops back and
   rebuilds with a wider retrieval, and if it still fails, it refuses
   to deploy.
"""

from __future__ import annotations

import re
from pathlib import Path

from llama_index.core import VectorStoreIndex

from .discovery import read_docs
from .models import EvalQuestion, EvalResult, EvalScore
from .rag import answer as rag_answer

DEFAULT_FLOOR = 0.60

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has",
    "are", "was", "were", "will", "can", "you", "your", "they", "their",
    "what", "does", "say", "about", "how", "who", "did", "does", "is",
}


def _content_words(text: str) -> set[str]:
    words = set(re.findall(r"[a-z][a-z\-]{2,}", text.lower()))
    return {w for w in words if w not in STOPWORDS}


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 20]


def _doc_title(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Title:"):
            return line.split("Title:", 1)[1].strip()
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return "this document"


def _word_list(text: str) -> list[str]:
    """Content words in order, with repeats kept so counts are real."""
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", text.lower())
            if w not in STOPWORDS]


def generate_questions(pack_dir: str | Path) -> list[EvalQuestion]:
    """Write 2 fixed questions per doc: one from the title, one from a topic word.

    The topic word is the most common word from the doc's own title that
    also appears in the text, so the question is always about something
    the doc actually talks about (for example "insurance" for the travel
    insurance doc, "library" for the public library doc). Ties break
    alphabetically, so the same pack always gives the same questions.
    """
    from collections import Counter

    docs = read_docs(pack_dir)
    questions: list[EvalQuestion] = []
    for name, text in sorted(docs.items()):
        title = _doc_title(text)
        counts = Counter(_word_list(text))
        title_words = [w for w in _content_words(title) if len(w) >= 4]
        topic = None
        for word in sorted(title_words, key=lambda w: (-counts.get(w, 0), w)):
            if counts.get(word, 0) > 0:
                topic = word
                break
        if topic is None:
            topic = counts.most_common(1)[0][0] if counts else "the document"
        questions.append(EvalQuestion(
            question=f"What does the document '{title}' say?",
            source_doc=name,
        ))
        questions.append(EvalQuestion(
            question=f"What does the document say about {topic}?",
            source_doc=name,
        ))
    return questions


def judge(question: str, answer_text: str, retrieved_text: str) -> tuple[float, float]:
    """Score one answer. Both scores are between 0 and 1."""
    if not answer_text or "could not find" in answer_text.lower():
        return 0.0, 0.0
    context_words = _content_words(retrieved_text)
    answer_sentences = _sentences(answer_text)
    if not answer_sentences:
        return 0.0, 0.0
    backed = 0
    for sentence in answer_sentences:
        words = _content_words(sentence)
        if words and len(words & context_words) / len(words) >= 0.5:
            backed += 1
    faithfulness = backed / len(answer_sentences)
    question_words = _content_words(question)
    answer_words = _content_words(answer_text)
    relevance = (len(question_words & answer_words) / len(question_words)) if question_words else 0.0
    return round(faithfulness, 4), round(relevance, 4)


def run_eval(index: VectorStoreIndex, pack_dir: str | Path,
             floor: float = DEFAULT_FLOOR, top_k: int = 3) -> EvalResult:
    """Ask every golden question, judge every answer, apply the gate."""
    from .rag import retrieve  # local import to avoid a cycle

    client = Path(pack_dir).name
    questions = generate_questions(pack_dir)
    scores: list[EvalScore] = []
    for item in questions:
        nodes = retrieve(index, item.question, top_k=top_k)
        retrieved_text = "\n".join(n.get_content() for n in nodes)
        ans = rag_answer(index, item.question, top_k=top_k)
        faith, rel = judge(item.question, ans.answer, retrieved_text)
        scores.append(EvalScore(question=item.question, source_doc=item.source_doc,
                                faithfulness=faith, relevance=rel))
    mean_faith = round(sum(s.faithfulness for s in scores) / len(scores), 4) if scores else 0.0
    mean_rel = round(sum(s.relevance for s in scores) / len(scores), 4) if scores else 0.0
    return EvalResult(
        client=client,
        questions_asked=len(scores),
        mean_faithfulness=mean_faith,
        mean_relevance=mean_rel,
        floor=floor,
        passed=mean_faith >= floor,
        scores=scores,
    )
