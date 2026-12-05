"""RAG build with LlamaIndex: index the client docs, answer from them.

The answerer here is extractive, not a generative LLM call. It retrieves
the most similar chunks, picks the sentences in those chunks that best
match the question, and returns them with the file they came from.
Every sentence in an answer can be traced back to a source chunk, which
is why the faithfulness judge in eval.py can measure it honestly.

Swap note: to use a generative LLM, replace `answer()` with a call to
an LLM that is given the retrieved chunks as context. The index, the
retriever and the citations stay the same.

Chunking note: LlamaIndex's default sentence splitter needs NLTK data
downloaded from the internet, which is blocked in some sandboxes. This
file chunks the docs itself with a plain regex and builds TextNode
objects directly, so the factory runs fully offline after the docs are
fetched. Chunk size is about 1,800 characters, close to a 512-token chunk.
"""

from __future__ import annotations

import re
from pathlib import Path

from llama_index.core import VectorStoreIndex
from llama_index.core.schema import TextNode

from .discovery import read_docs
from .embeddings import HashEmbedding
from .models import Answer, Citation

CHUNK_CHARS = 1800

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has",
    "are", "was", "were", "will", "can", "you", "your", "they", "their",
    "what", "does", "say", "about", "how", "who", "does", "did", "does",
}


def _content_words(text: str) -> set[str]:
    words = set(re.findall(r"[a-z][a-z\-]{2,}", text.lower()))
    return {w for w in words if w not in STOPWORDS}


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 20]


def _chunk_text(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """Split text into chunks on sentence boundaries."""
    chunks: list[str] = []
    current = ""
    for sentence in _sentences(text):
        if current and len(current) + len(sentence) + 1 > size:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip() if current else sentence
    if current:
        chunks.append(current)
    return chunks or [text]


def build_index(pack_dir: str | Path) -> tuple[VectorStoreIndex, int]:
    """Build a LlamaIndex vector index from the pack docs.

    Returns (index, chunk_count). Chunk count is the number of nodes
    we built, so the number reported is the real one.
    """
    docs = read_docs(pack_dir)
    if not docs:
        raise FileNotFoundError(f"no docs found in {pack_dir}")
    nodes: list[TextNode] = []
    for name, text in sorted(docs.items()):
        for i, chunk in enumerate(_chunk_text(text)):
            nodes.append(TextNode(
                text=chunk,
                metadata={"doc": name, "chunk": i},
                id_=f"{name}-{i}",
            ))
    index = VectorStoreIndex(nodes, embed_model=HashEmbedding(), show_progress=False)
    return index, len(nodes)


def retrieve(index: VectorStoreIndex, question: str, top_k: int = 3):
    """Return the top-k retrieved nodes for a question."""
    retriever = index.as_retriever(similarity_top_k=top_k)
    return retriever.retrieve(question)


def answer(index: VectorStoreIndex, question: str, top_k: int = 3) -> Answer:
    """Answer a question from the retrieved chunks, with citations."""
    nodes = retrieve(index, question, top_k=top_k)
    if not nodes:
        return Answer(
            answer="I could not find that in the client documents.",
            citations=[], used_fallback=True, question=question,
        )
    question_words = _content_words(question)
    scored: list[tuple[float, str, str, float]] = []
    for node in nodes:
        text = node.get_content()
        doc = node.metadata.get("doc", "unknown")
        for sentence in _sentences(text):
            overlap = len(_content_words(sentence) & question_words)
            if overlap > 0:
                scored.append((overlap, sentence, doc, float(node.score or 0.0)))
    if not scored:
        return Answer(
            answer="I could not find that in the client documents.",
            citations=[
                Citation(doc=n.metadata.get("doc", "unknown"), score=float(n.score or 0.0))
                for n in nodes
            ],
            used_fallback=True, question=question,
        )
    scored.sort(key=lambda item: item[0], reverse=True)
    best = scored[:2]
    seen: list[str] = []
    for _, sentence, _, _ in best:
        if sentence not in seen:
            seen.append(sentence)
    citations: list[Citation] = []
    for _, _, doc, score in best:
        if doc not in [c.doc for c in citations]:
            citations.append(Citation(doc=doc, score=round(score, 4)))
    return Answer(answer=" ".join(seen), citations=citations,
                  used_fallback=False, question=question)
