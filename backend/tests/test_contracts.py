from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.contracts import interfaces  # noqa: F401  (checks that the file imports)
from app.contracts.schemas import (
    CacheEntry,
    CacheScope,
    ChatRequest,
    ErrorCode,
    ErrorDetail,
    ErrorResponse,
    FailureSwitchRequest,
    MetricsTotals,
)


def make_entry(**changes) -> CacheEntry:
    now = datetime.now(UTC)
    values = {
        "cache_id": "abc",
        "scope": CacheScope(ai_model="model-1", language="en"),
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


def test_question_is_trimmed():
    assert ChatRequest(question="  What is RAG?  ").question == "What is RAG?"


def test_blank_question_is_rejected():
    with pytest.raises(ValidationError):
        ChatRequest(question="   ")


def test_unknown_request_fields_are_rejected():
    with pytest.raises(ValidationError):
        ChatRequest(question="What is RAG?", ai_model="expensive-model")


def test_entry_survives_a_json_round_trip():
    entry = make_entry()
    assert CacheEntry.model_validate_json(entry.model_dump_json()) == entry


def test_wrong_embedding_size_is_rejected():
    with pytest.raises(ValidationError):
        make_entry(embedding_dimensions=1024)


def test_expiry_before_creation_is_rejected():
    with pytest.raises(ValidationError):
        make_entry(expires_at=datetime.now(UTC) - timedelta(days=1))


def test_metrics_totals_must_add_up():
    values = {
        "exact_hits": 2,
        "semantic_hits": 1,
        "misses": 3,
        "bypasses": 1,
        "average_response_time_ms": 120.5,
        "net_cost_saved": -0.01,
    }
    assert MetricsTotals(total_requests=7, **values).total_requests == 7
    with pytest.raises(ValidationError):
        MetricsTotals(total_requests=8, **values)


@pytest.mark.parametrize("value", ["yes", 1, None])
def test_failure_switch_accepts_only_true_or_false(value):
    with pytest.raises(ValidationError):
        FailureSwitchRequest(enabled=value)


def test_error_has_the_agreed_shape():
    error = ErrorResponse(
        error=ErrorDetail(
            code=ErrorCode.QUESTION_TOO_LONG,
            message="Your question is too long.",
            request_id="req-1",
        )
    )
    assert error.model_dump(mode="json") == {
        "error": {
            "code": "question_too_long",
            "message": "Your question is too long.",
            "request_id": "req-1",
        }
    }
