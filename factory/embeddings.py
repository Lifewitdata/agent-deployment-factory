"""A small local embedding for LlamaIndex, with no external service.

Why this exists: the demo has to run on a laptop with no paid embedding
API key. This embedding turns text into a 256-number vector by hashing
each word into a slot and counting it, then normalising the vector to
length 1. Words that appear in both a question and a document land in
the same slots, so similar texts get similar vectors.

This is honest about what it is: a word-hash embedding, good enough for
a small demo pack and for showing the retrieval flow end to end. In a
real client deployment you would swap this one class for OpenAIEmbeddings
or another hosted embedding model, and nothing else in the code changes.
"""

from __future__ import annotations

import hashlib
import math
import re

from llama_index.core.embeddings import BaseEmbedding

DIM = 256


def _vector(text: str, dim: int = DIM) -> list[float]:
    vec = [0.0] * dim
    for word in re.findall(r"[a-z][a-z\-]{2,}", text.lower()):
        slot = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16) % dim
        vec[slot] += 1.0
    length = math.sqrt(sum(v * v for v in vec))
    if length == 0:
        return vec
    return [v / length for v in vec]


class HashEmbedding(BaseEmbedding):
    """Deterministic word-hash embedding. No network, no model download."""

    dim: int = DIM

    @classmethod
    def class_name(cls) -> str:
        return "hash_embedding"

    def _get_text_embedding(self, text: str) -> list[float]:
        return _vector(text, self.dim)

    def _get_query_embedding(self, query: str) -> list[float]:
        return _vector(query, self.dim)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._get_query_embedding(query)
