from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.contracts import interfaces  # noqa: F401  (checks that the file imports)
from app.contracts.schemas import CacheEntry, CacheScope, ChatRequest


def make_entry(**changes) -> CacheEntry:
    now = datetime.now(UTC)
    values = {
        "cache_id": "abc",
        "scope": CacheScope(customer_id="acme", ai_model="model-1", language="en"),
        "question": "What is RAG?",
        "answer": "Retrieval-augmented generation.",
        "embedding": [0.1, 0.2, 0.3],
        "embedding_model": "embed-1",
        "embedding_dimensions": 3,
        "created_at": now,
        "expires_at": now + timedelta(hours=1),
        "origin_region": "us-east-1",
    }
    return CacheEntry(**(values | changes))


def test_question_is_trimmed_and_language_defaults_to_english():
    request = ChatRequest(question="  What is RAG?  ")
    assert request.question == "What is RAG?"
    assert request.language == "en"


def test_blank_question_is_rejected():
    with pytest.raises(ValidationError):
        ChatRequest(question="   ")


def test_customer_cannot_be_chosen_in_the_request_body():
    with pytest.raises(ValidationError):
        ChatRequest(question="What is RAG?", customer_id="someone-else")


def test_entry_survives_a_json_round_trip():
    entry = make_entry()
    assert CacheEntry.model_validate_json(entry.model_dump_json()) == entry


def test_wrong_embedding_size_is_rejected():
    with pytest.raises(ValidationError):
        make_entry(embedding_dimensions=1024)


def test_expiry_before_creation_is_rejected():
    with pytest.raises(ValidationError):
        make_entry(expires_at=datetime.now(UTC) - timedelta(days=1))
