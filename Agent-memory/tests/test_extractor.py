"""Tests for the auto-extractor."""

import pytest
from agent_memory.extractor import extract_from_text, ExtractedMemory


SAMPLE_CONVERSATION = """
User: What stack are we using for the backend?
Assistant: We use Python with FastAPI, and PostgreSQL for the database.
User: Good. We decided to switch from REST to GraphQL last week.
Assistant: Got it. Code style is Black formatter with 88 char line limit.
User: Right. We must not store any PII in the logs.
Assistant: Understood. Goal is to reduce p99 latency below 100ms.
User: Sarah owns the auth service.
"""


def test_extracts_tech_stack():
    results = extract_from_text(SAMPLE_CONVERSATION)
    categories = [m.category for m in results]
    assert "tech_stack" in categories


def test_extracts_decisions():
    results = extract_from_text(SAMPLE_CONVERSATION)
    categories = [m.category for m in results]
    assert "decision" in categories


def test_extracts_preferences():
    results = extract_from_text(SAMPLE_CONVERSATION)
    categories = [m.category for m in results]
    assert "preference" in categories


def test_extracts_constraints():
    results = extract_from_text(SAMPLE_CONVERSATION)
    categories = [m.category for m in results]
    assert "constraint" in categories


def test_extracts_goals():
    results = extract_from_text(SAMPLE_CONVERSATION)
    categories = [m.category for m in results]
    assert "goal" in categories


def test_no_duplicates():
    results = extract_from_text(SAMPLE_CONVERSATION)
    contents = [m.content.lower() for m in results]
    assert len(contents) == len(set(contents))


def test_sorted_by_importance():
    results = extract_from_text(SAMPLE_CONVERSATION)
    importances = [m.importance for m in results]
    assert importances == sorted(importances, reverse=True)


def test_empty_text_returns_empty():
    assert extract_from_text("") == []
    assert extract_from_text("   \n\n  ") == []


def test_returns_extracted_memory_objects():
    results = extract_from_text(SAMPLE_CONVERSATION)
    for r in results:
        assert isinstance(r, ExtractedMemory)
        assert r.content
        assert r.category
        assert 1 <= r.importance <= 10
        assert r.evidence


def test_min_length_filter():
    short = extract_from_text("Use it.")
    for m in short:
        assert len(m.content) >= 8
