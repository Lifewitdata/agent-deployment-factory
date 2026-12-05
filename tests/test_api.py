"""Tests for the FastAPI: auth, validation, rate limit, answers."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main

KEY = "test-key-123"


@pytest.fixture(scope="module")
def client():
    main.RATE_LIMIT_PER_MINUTE = 100
    main.reset_rate_limit()
    with TestClient(main.app) as test_client:
        yield test_client


def test_health_is_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["client"] == "bluebird-travel"
    assert body["docs_indexed"] == 4
    assert body["chunks"] == 13


def test_ask_without_a_key_is_401(client):
    resp = client.post("/ask", json={"question": "What is travel insurance?"})
    assert resp.status_code == 401


def test_ask_with_a_wrong_key_is_401(client):
    resp = client.post("/ask", headers={"X-API-Key": "wrong-key"},
                       json={"question": "What is travel insurance?"})
    assert resp.status_code == 401


def test_ask_with_a_key_answers_with_citations(client):
    resp = client.post("/ask", headers={"X-API-Key": KEY},
                       json={"question": "What does the document say about travel insurance?"})
    assert resp.status_code == 200
    body = resp.json()
    assert "insurance" in body["answer"].lower()
    assert body["citations"]
    assert body["citations"][0]["doc"] == "03-foreign-travel-insurance.md"
    assert body["used_fallback"] is False


def test_ask_with_a_too_short_question_is_422(client):
    resp = client.post("/ask", headers={"X-API-Key": KEY}, json={"question": "hi"})
    assert resp.status_code == 422


def test_rate_limit_returns_429(client):
    main.RATE_LIMIT_PER_MINUTE = 2
    main.reset_rate_limit()
    for _ in range(2):
        resp = client.post("/ask", headers={"X-API-Key": KEY},
                           json={"question": "What is travel insurance?"})
        assert resp.status_code == 200
    resp = client.post("/ask", headers={"X-API-Key": KEY},
                       json={"question": "What is travel insurance?"})
    assert resp.status_code == 429
    main.RATE_LIMIT_PER_MINUTE = 100
    main.reset_rate_limit()


def test_ticket_endpoint_creates_a_ticket(client):
    tickets_file = Path("deployments/bluebird-travel/tickets.jsonl")
    before = tickets_file.read_text(encoding="utf-8") if tickets_file.exists() else ""
    resp = client.post("/ticket", headers={"X-API-Key": KEY},
                       json={"category": "refund",
                             "summary": "Passenger wants a refund for a delayed flight",
                             "priority": "high"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "open"
    assert body["ticket_id"].startswith("T-bluebird-travel-")
    # Clean up the ticket this test created, so tests leave no trace.
    if tickets_file.exists():
        tickets_file.write_text(before, encoding="utf-8")
