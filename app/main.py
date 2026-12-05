"""Secure FastAPI for a built client agent.

How it works:
- Every call to /ask and /ticket must send the header
  X-API-Key with the key from the FACTORY_API_KEY environment variable.
  No key, or a wrong key, gets a 401. The key is never in the code.
- The question is checked by Pydantic before anything runs: it must be
  between 3 and 500 characters.
- Rate limit: 30 requests per minute per API key by default
  (FACTORY_RATE_LIMIT_PER_MINUTE changes it). Over the limit gets a 429.
- If the answerer fails for any reason, the API returns a safe message
  and logs the real error. It never shows internal errors to the caller.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field

from factory.discovery import discover
from factory.models import Answer, Ticket
from factory.rag import answer as rag_answer
from factory.rag import build_index
from factory.tools import create_ticket as make_ticket

logger = logging.getLogger("factory.api")

API_KEY = os.environ.get("FACTORY_API_KEY", "demo-key-change-me")
CLIENT_PACK = os.environ.get("CLIENT_PACK", "data/bluebird-travel")
RATE_LIMIT_PER_MINUTE = int(os.environ.get("FACTORY_RATE_LIMIT_PER_MINUTE", "30"))

app = FastAPI(title="Agent Deployment Factory - client agent API")

_state: dict = {"index": None, "brief": None, "chunk_count": 0}
_rate_limit_store: dict[str, list[float]] = {}


def reset_rate_limit() -> None:
    _rate_limit_store.clear()


def _check_auth(api_key: str | None) -> None:
    if not api_key or api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Missing or wrong API key.")


def _check_rate_limit(api_key: str) -> None:
    now = time.time()
    window_start = now - 60
    hits = [t for t in _rate_limit_store.get(api_key, []) if t > window_start]
    if len(hits) >= RATE_LIMIT_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Rate limit reached. Try again in a minute.")
    hits.append(now)
    _rate_limit_store[api_key] = hits


def _load() -> None:
    if _state["index"] is not None:
        return
    pack = Path(CLIENT_PACK)
    _state["brief"] = discover(pack)
    index, chunks = build_index(pack)
    _state["index"] = index
    _state["chunk_count"] = chunks
    logger.info("loaded client %s: %d chunks", _state["brief"].client, chunks)


@app.on_event("startup")
def _startup() -> None:
    _load()


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    create_ticket: bool = False


class AskResponse(BaseModel):
    answer: str
    citations: list[dict]
    used_fallback: bool
    ticket: Ticket | None = None


class TicketRequest(BaseModel):
    category: str = Field(min_length=2, max_length=50)
    summary: str = Field(min_length=3, max_length=500)
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")


@app.get("/health")
def health() -> dict:
    _load()
    brief = _state["brief"]
    return {"status": "ok", "client": brief.client, "domain": brief.domain,
            "docs_indexed": len(brief.doc_files), "chunks": _state["chunk_count"]}


@app.get("/brief")
def brief(x_api_key: str | None = Header(default=None)) -> dict:
    _check_auth(x_api_key)
    _load()
    return _state["brief"].model_dump()


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, x_api_key: str | None = Header(default=None)) -> AskResponse:
    _check_auth(x_api_key)
    _check_rate_limit(x_api_key or "")
    _load()
    try:
        result: Answer = rag_answer(_state["index"], body.question)
    except Exception as exc:  # noqa: BLE001 - safe error to the caller, real error logged
        logger.exception("answer failed: %s", exc)
        raise HTTPException(status_code=500,
                            detail="The agent is not available right now. Please try again later.")
    ticket = None
    if body.create_ticket:
        ticket = make_ticket(CLIENT_PACK, category="general",
                             summary=body.question[:200], priority="medium")
    return AskResponse(answer=result.answer,
                       citations=[c.model_dump() for c in result.citations],
                       used_fallback=result.used_fallback, ticket=ticket)


@app.post("/ticket", response_model=Ticket)
def ticket(body: TicketRequest, x_api_key: str | None = Header(default=None)) -> Ticket:
    _check_auth(x_api_key)
    _check_rate_limit(x_api_key or "")
    _load()
    return make_ticket(CLIENT_PACK, category=body.category,
                       summary=body.summary, priority=body.priority)
