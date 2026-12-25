"""These tests use the real Valkey from docker compose."""
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from valkey import Valkey
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.cache.client import ValkeyCacheStore
from app.cache.matching import make_cache_id
from app.contracts.schemas import CacheEntry, CacheScope


@pytest.fixture
def store() -> ValkeyCacheStore:
    client = Valkey(host="localhost", port=6379, socket_connect_timeout=1)
    try:
        client.ping()
    except ValkeyConnectionError:
        pytest.skip("Valkey is not running. Start it with: docker compose up -d --wait")
    # Tiny 3-number embeddings keep the tests easy to read.
    store = ValkeyCacheStore(client, embedding_model="embed-1", dimensions=3)
    store.create_index()
    return store


@pytest.fixture
def scope() -> CacheScope:
    # A new model name for each test, so tests never see each other's answers.
    return CacheScope(ai_model=f"test-{uuid4()}", language="en")


def make_entry(scope: CacheScope, question: str, embedding, **changes) -> CacheEntry:
    now = datetime.now(UTC)
    values = {
        "cache_id": make_cache_id(scope, question),
        "scope": scope,
        "question": question,
        "answer": f"Answer to: {question}",
        "embedding": embedding,
        "embedding_model": "embed-1",
        "embedding_dimensions": 3,
        "created_at": now,
        "expires_at": now + timedelta(minutes=1),
        "origin_region": "us-east-1",
    }
    return CacheEntry(**(values | changes))


def test_same_question_is_found(store, scope):
    entry = make_entry(scope, "What is RAG?", [1, 0, 0])
    store.save(entry)
    assert store.find_exact(scope, "What  is RAG?") == entry  # extra space is fine


def test_new_question_is_not_found(store, scope):
    assert store.find_exact(scope, "What is RAG?") is None
    assert store.find_closest(scope, [1, 0, 0]) is None


def test_closest_question_is_found(store, scope):
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0]))
    store.save(make_entry(scope, "How do planes fly?", [0, 1, 0]))
    match = store.find_closest(scope, [0.9, 0.1, 0])
    assert match.entry.question == "What is RAG?"
    assert match.similarity_score == pytest.approx(0.994, abs=0.001)


@pytest.mark.parametrize("change", [{"ai_model": "other-model"}, {"language": "fr"}])
def test_answers_are_not_shared_across_models_or_languages(store, scope, change):
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0]))
    other_scope = scope.model_copy(update=change)
    assert store.find_exact(other_scope, "What is RAG?") is None
    assert store.find_closest(other_scope, [1, 0, 0]) is None


def test_other_embedding_models_are_not_compared(store, scope):
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0], embedding_model="old"))
    assert store.find_closest(scope, [1, 0, 0]) is None


def test_expired_answer_is_not_reused(store, scope):
    now = datetime.now(UTC)
    old = {"created_at": now - timedelta(hours=2), "expires_at": now - timedelta(hours=1)}
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0], **old))
    assert store.find_exact(scope, "What is RAG?") is None
    assert store.find_closest(scope, [1, 0, 0]) is None


def test_saved_answer_gets_an_expiry_time(store, scope):
    entry = make_entry(scope, "What is RAG?", [1, 0, 0])
    store.save(entry)
    assert 0 < store.client.ttl(f"answer:{entry.cache_id}") <= 60


def test_saving_twice_replaces_the_old_answer(store, scope):
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0], answer="Old"))
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0], answer="New"))
    assert store.find_exact(scope, "What is RAG?").answer == "New"

def test_search_works_again_after_the_index_is_lost(store, scope):
    # Use a separate index, so we never delete the one the app uses.
    store.index_name = f"test-{uuid4()}"
    store.create_index()
    store.save(make_entry(scope, "What is RAG?", [1, 0, 0]))
    store.client.execute_command("FT.DROPINDEX", store.index_name)
    try:
        # The first search creates the index again and counts as a miss.
        assert store.find_closest(scope, [1, 0, 0]) is None

        # Valkey fills the index in the background, so allow it up to 5 seconds.
        deadline = time.monotonic() + 5
        while (match := store.find_closest(scope, [1, 0, 0])) is None:
            assert time.monotonic() < deadline, "the index was not filled in time"
            time.sleep(0.05)
        assert match.entry.question == "What is RAG?"
    finally:
        store.client.execute_command("FT.DROPINDEX", store.index_name)