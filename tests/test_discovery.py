"""Tests for discovery: reading a client pack and writing a brief."""

import pytest

from factory.discovery import discover


def test_bluebird_brief():
    brief = discover("data/bluebird-travel")
    assert brief.client == "bluebird-travel"
    assert brief.domain == "travel"
    assert len(brief.doc_files) == 4
    assert brief.doc_chars == 17254
    assert len(brief.tables) == 1
    assert brief.tables[0].name == "airports"
    assert brief.tables[0].rows == 7698
    assert "iata" in brief.tables[0].columns
    assert brief.topics
    assert brief.gaps == []


def test_harbour_brief():
    brief = discover("data/harbour-library")
    assert brief.client == "harbour-library"
    assert brief.domain == "library"
    assert len(brief.doc_files) == 4
    assert brief.doc_chars == 24314
    assert brief.tables[0].name == "books"
    assert brief.tables[0].rows == 10000
    assert brief.gaps == []


def test_missing_pack_raises():
    with pytest.raises(FileNotFoundError):
        discover("data/no-such-client")
