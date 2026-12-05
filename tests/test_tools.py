"""Tests for the two tools: lookup and ticket creation."""

from factory.tools import create_ticket, lookup_table, run_with_retries


def test_lookup_airport_by_iata():
    result = lookup_table("data/bluebird-travel", "LHR")
    assert result["ok"] is True
    assert result["matches"][0]["name"] == "London Heathrow Airport"
    assert result["matches"][0]["city"] == "London"


def test_lookup_airport_by_city():
    result = lookup_table("data/bluebird-travel", "London")
    assert result["ok"] is True
    assert len(result["matches"]) >= 2
    assert all("London" in m["name"] or "London" in m["city"] for m in result["matches"])


def test_lookup_book_by_title():
    result = lookup_table("data/harbour-library", "Hunger Games")
    assert result["ok"] is True
    assert "Hunger Games" in result["matches"][0]["title"]


def test_lookup_no_match_is_a_clear_note_not_a_crash():
    result = lookup_table("data/harbour-library", "zzzz-no-such-book")
    assert result["ok"] is True
    assert result["matches"] == []
    assert "No match" in result["note"]


def test_lookup_missing_table_is_a_safe_error():
    result = lookup_table("data/no-such-client", "London")
    assert result["ok"] is False
    assert "error" in result


def test_create_ticket_writes_a_numbered_ticket(tmp_path):
    ticket = create_ticket("data/bluebird-travel", "refund",
                           "Passenger wants a refund for a delayed flight",
                           "high", tickets_dir=tmp_path)
    assert ticket.ticket_id == "T-bluebird-travel-001"
    assert ticket.status == "open"
    assert ticket.priority == "high"
    saved = (tmp_path / "tickets.jsonl").read_text(encoding="utf-8")
    assert "T-bluebird-travel-001" in saved

    second = create_ticket("data/bluebird-travel", "refund",
                           "Second refund request", "low", tickets_dir=tmp_path)
    assert second.ticket_id == "T-bluebird-travel-002"


def test_retries_end_in_a_safe_error():
    def always_fails():
        raise RuntimeError("boom")

    result = run_with_retries(always_fails)
    assert result["ok"] is False
    assert "not available right now" in result["error"]
