"""Shared data models for the Agent Deployment Factory.

Everything the factory passes around is one of these models, so the API,
the tools and the eval all agree on the same shapes.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class TableInfo(BaseModel):
    """One structured table found in a client pack."""

    name: str
    path: str
    rows: int
    columns: list[str]


class ClientBrief(BaseModel):
    """What the factory learned about a client from its folder.

    Produced by discovery, used by every later step. No field here is
    guessed: every value comes from reading the files in the pack.
    """

    client: str
    domain: str
    doc_files: list[str]
    doc_chars: int
    tables: list[TableInfo]
    topics: list[str]
    gaps: list[str]


class Citation(BaseModel):
    """One source chunk behind an answer."""

    doc: str
    score: float


class Answer(BaseModel):
    """A structured answer from a built client agent."""

    answer: str
    citations: list[Citation]
    used_fallback: bool = False
    question: str = ""


class Ticket(BaseModel):
    """A structured support ticket created by the agent's tool."""

    ticket_id: str
    client: str
    category: str
    priority: str = Field(pattern="^(low|medium|high)$")
    summary: str = Field(min_length=3, max_length=500)
    status: str = "open"


class EvalQuestion(BaseModel):
    """One auto-generated golden question, with the doc it came from."""

    question: str
    source_doc: str


class EvalScore(BaseModel):
    """Scores for one golden question."""

    question: str
    source_doc: str
    faithfulness: float
    relevance: float


class EvalResult(BaseModel):
    """The full eval run for one built client agent."""

    client: str
    questions_asked: int
    mean_faithfulness: float
    mean_relevance: float
    floor: float
    passed: bool
    scores: list[EvalScore]
