"""These tests use fakes for everything, so nothing needs to be running."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from botocore.exceptions import EndpointConnectionError
from fastapi.testclient import TestClient
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.analytics.popular import APPROVED_QUESTIONS, get_approved_questions
from app.cache.safety import is_safe_to_cache
from app.contracts.schemas import (
    CacheMatch,
    CacheStatus,
    EmbeddingResult,
    GenerationResult,
)
from app.core.config import Settings
from app.core.rate_limit import limit_questions
from app.inference import gateway as gateway_module
from app.inference.bedrock import AiError, AiTimeoutError
from app.inference.gateway import ChatGateway
from app.main import app

# Made-up meanings: the RAG questions are close, and DNS is not.
MEANINGS = {
    "What is RAG?": [1.0, 0.0],
    "Can you explain RAG?": [0.9, 0.1],
    "What is DNS?": [0.0, 1.0],
    # Titan scores these two 0.98, but they need different answers.
    "How do I copy a file from S3 to EC2?": [0.70, 0.71],
    "How do I copy a file from EC2 to S3?": [0.71, 0.70],
}


class FakeAi:
    """Pretends to be both AI models, and counts the LLM calls."""

    def __init__(self):
        self.llm_calls = 0
        self.error = None

    def embed(self, text):
        return EmbeddingResult(vector=MEANINGS[text], input_tokens=5)

    def generate(self, question, language):
        self.llm_calls += 1
        time.sleep(0.05)  # a real LLM is slow, so other requests have to wait
        if self.error:
            raise self.error
        return GenerationResult(
            answer=f"Answer to: {question}", input_tokens=50, output_tokens=60
        )


class FakeStore:
    """A cache in memory."""

    def __init__(self):
        self.entries = []

    def find_exact(self, scope, question):
        for entry in self.entries:
            if entry.scope == scope and entry.question == question:
                return entry
        return None

    def find_closest(self, scope, embedding):
        matches = [
            CacheMatch(
                entry=entry,
                similarity_score=sum(
                    a * b for a, b in zip(embedding, entry.embedding, strict=True)
                ),
            )
            for entry in self.entries
            if entry.scope == scope
        ]
        return max(matches, key=lambda match: match.similarity_score, default=None)

    def save(self, entry):
        self.entries.append(entry)


class FakeLocks:
    """A lock in memory."""

    def __init__(self):
        self.held = set()
        self.guard = threading.Lock()

    def acquire(self, name, ttl_seconds):
        with self.guard:
            if name in self.held:
                return None
            self.held.add(name)
            return "token"

    def release(self, name, token):
        self.held.discard(name)


class FakeDatabase:
    """Remembers saved answers and metrics."""

    def __init__(self):
        self.entries = []
        self.metrics = []

    def save(self, entry):
        self.entries.append(entry)

    def record(self, metric):
        self.metrics.append(metric)


class Broken:
    """Every function raises this error, like a service that is down."""

    def __init__(self, error):
        self.error = error

    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise self.error

        return fail


@pytest.fixture
def ai():
    return FakeAi()


@pytest.fixture
def database():
    return FakeDatabase()


@pytest.fixture
def no_rate_limit():
    # The rate limit has its own tests in test_rate_limit.py.
    app.dependency_overrides[limit_questions] = lambda: None
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def gateway(ai, database):
    settings = Settings(
        _env_file=None, text_model_id="m", admin_key="k", embedding_dimensions=2
    )
    return ChatGateway(settings, FakeStore(), FakeLocks(), ai, ai, database, database)


def test_new_question_is_a_miss_and_is_saved(gateway, ai, database):
    response = gateway.answer("What is RAG?")
    assert response.cache_status == CacheStatus.MISS
    assert ai.llm_calls == 1
    assert len(gateway.store.entries) == len(database.entries) == 1
    assert response.net_cost_saved < 0  # we paid for the embedding too


def test_same_question_is_an_exact_hit(gateway, ai):
    first = gateway.answer("What is RAG?")
    second = gateway.answer("What is RAG?")
    assert second.cache_status == CacheStatus.EXACT_HIT
    assert second.answer == first.answer
    assert second.net_cost_saved > 0
    assert ai.llm_calls == 1


def test_approved_question_is_counted_even_when_asked_in_other_words(gateway, database):
    approved = get_approved_questions(gateway.settings)
    for question in ["What is RAG?", "What is RAG?", "Can you explain RAG?"]:
        gateway.answer(question)
    counted = [approved.get(metric.cache_id) for metric in database.metrics]
    assert counted == ["What is RAG?"] * 3


def test_every_approved_question_can_be_cached():
    assert [q for q in APPROVED_QUESTIONS if not is_safe_to_cache(q, "en")] == []


def test_swapped_question_does_not_reuse_the_answer(gateway, ai):
    gateway.answer("How do I copy a file from S3 to EC2?")
    response = gateway.answer("How do I copy a file from EC2 to S3?")
    assert response.cache_status == CacheStatus.MISS
    assert ai.llm_calls == 2


def test_same_meaning_is_a_semantic_hit(gateway, ai):
    gateway.answer("What is RAG?")
    response = gateway.answer("Can you explain RAG?")
    assert response.cache_status == CacheStatus.SEMANTIC_HIT
    assert response.answer == "Answer to: What is RAG?"
    assert response.similarity_score == pytest.approx(0.9)
    assert ai.llm_calls == 1


def test_different_question_is_a_miss(gateway, ai):
    gateway.answer("What is RAG?")
    assert gateway.answer("What is DNS?").cache_status == CacheStatus.MISS
    assert ai.llm_calls == 2


@pytest.mark.parametrize("question", ["What is the weather?", "Where is my order?"])
def test_unsafe_questions_never_touch_the_cache(gateway, ai, database, question):
    gateway.store = Broken(AssertionError("the cache was used"))
    for _ in range(2):
        assert gateway.answer(question).cache_status == CacheStatus.BYPASS
    assert ai.llm_calls == 2
    assert database.entries == []


def test_ten_identical_questions_make_one_llm_call(gateway, ai):
    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(gateway.answer, ["What is RAG?"] * 10))
    assert ai.llm_calls == 1
    assert {response.answer for response in responses} == {"Answer to: What is RAG?"}
    statuses = [response.cache_status for response in responses]
    assert statuses.count(CacheStatus.MISS) == 1


def test_identical_questions_fail_together_after_one_failed_llm_call(gateway, ai):
    ai.error = AiError()

    def ask(_):
        with pytest.raises(AiError):
            gateway.answer("What is RAG?")

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(ask, range(10)))
    assert ai.llm_calls == 1
    assert gateway.locks.held == set()


def test_waiting_for_another_request_has_a_limit(gateway, ai, monkeypatch):
    monkeypatch.setattr(gateway_module, "WAIT_SECONDS", 0.2)
    monkeypatch.setattr(gateway.locks, "acquire", lambda name, ttl_seconds: None)
    with pytest.raises(AiTimeoutError):
        gateway.answer("What is RAG?")
    assert ai.llm_calls == 0


def test_permanent_saves_wait_until_after_the_reply(gateway, database):
    tasks = []
    gateway.answer("What is RAG?", later=lambda *task: tasks.append(task))
    assert database.entries == database.metrics == []
    for task, *values in tasks:
        task(*values)
    assert len(database.entries) == len(database.metrics) == 1


def test_valkey_down_still_gives_an_answer(gateway):
    gateway.store = gateway.locks = Broken(ValkeyConnectionError())
    assert gateway.answer("What is RAG?").cache_status == CacheStatus.BYPASS


def test_dynamodb_down_still_gives_an_answer(gateway):
    error = EndpointConnectionError(endpoint_url="dynamodb")
    gateway.repository = gateway.recorder = Broken(error)
    assert gateway.answer("What is RAG?").cache_status == CacheStatus.MISS


def test_lock_is_released_when_the_llm_fails(gateway, ai):
    ai.error = AiError()
    with pytest.raises(AiError):
        gateway.answer("What is RAG?")
    assert gateway.locks.held == set()
    assert gateway.store.entries == []


def test_every_question_is_recorded(gateway, database):
    for question in ["What is RAG?", "What is RAG?", "What is the weather?"]:
        gateway.answer(question)
    statuses = [metric.cache_status for metric in database.metrics]
    assert statuses == [CacheStatus.MISS, CacheStatus.EXACT_HIT, CacheStatus.BYPASS]


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"question": "What is RAG?"}, 200),
        ({"question": "a" * 2001}, 413),
        ({"question": "What is RAG?", "language": "fr"}, 422),
    ],
)
def test_chat_address_gives_the_right_status_code(
    gateway, database, no_rate_limit, body, status
):
    app.state.chat_gateway = gateway
    response = TestClient(app).post("/v1/chat/completions", json=body)
    assert response.status_code == status
    assert len(database.entries) == len(database.metrics) == (status == 200)


def test_llm_failure_returns_502(gateway, ai, no_rate_limit):
    ai.error = AiError()
    app.state.chat_gateway = gateway
    response = TestClient(app).post(
        "/v1/chat/completions", json={"question": "What is RAG?"}
    )
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ai_error"
