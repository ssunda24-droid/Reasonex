"""Most of these tests use the real Valkey from docker compose."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from valkey import Valkey
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.contracts.schemas import CacheStatus, ChatResponse
from app.core import rate_limit
from app.core.config import Settings
from app.core.rate_limit import RateLimiter, TooManyRequestsError
from app.main import app

# A fixed time, so a test never runs into the next minute. It is noon in the year 2100,
# because Valkey deletes a counter straight away if its end is in the past.
NOON = 4_102_488_000


@pytest.fixture(autouse=True)
def separate_counters(monkeypatch):
    # New counter names for each test, so we never touch the real counters.
    monkeypatch.setattr(rate_limit, "KEY_PREFIX", f"test-limit-{uuid4()}:")
    monkeypatch.setattr(rate_limit.time, "time", lambda: NOON)


def make_limiter(client, per_minute=3, per_day=100) -> RateLimiter:
    settings = Settings(
        _env_file=None,
        text_model_id="m",
        admin_key="k",
        questions_per_minute=per_minute,
        questions_per_day=per_day,
    )
    return RateLimiter(client, settings)


def count_allowed(limiter, visitors) -> int:
    """Ask once for each visitor in the list. Return how many were allowed."""
    allowed = 0
    for visitor in visitors:
        try:
            limiter.check(visitor)
            allowed += 1
        except TooManyRequestsError:
            pass  # expected: this test only counts the others
    return allowed


@pytest.fixture
def valkey():
    client = Valkey(host="localhost", port=6379, socket_connect_timeout=1)
    try:
        client.ping()
    except ValkeyConnectionError:
        pytest.skip("Valkey is not running. Start it with: docker compose up -d --wait")
    yield client
    for key in client.scan_iter(f"{rate_limit.KEY_PREFIX}*"):
        client.delete(key)


@pytest.fixture
def broken_valkey():
    return Valkey(host="localhost", port=1, socket_connect_timeout=1)


def test_one_visitor_is_stopped_but_others_are_not(valkey):
    limiter = make_limiter(valkey)
    assert count_allowed(limiter, ["1.1.1.1"] * 5) == 3
    assert count_allowed(limiter, ["2.2.2.2"]) == 1


def test_visitor_can_ask_again_in_the_next_minute(valkey, monkeypatch):
    limiter = make_limiter(valkey)
    assert count_allowed(limiter, ["1.1.1.1"] * 5) == 3
    monkeypatch.setattr(rate_limit.time, "time", lambda: NOON + 60)
    assert count_allowed(limiter, ["1.1.1.1"]) == 1


def test_everyone_together_has_a_daily_limit(valkey):
    limiter = make_limiter(valkey, per_day=4)
    assert count_allowed(limiter, [f"1.1.1.{n}" for n in range(6)]) == 4


def test_blocked_questions_do_not_use_up_the_daily_limit(valkey):
    limiter = make_limiter(valkey, per_day=5)
    count_allowed(limiter, ["1.1.1.1"] * 50)
    assert count_allowed(limiter, ["2.2.2.2"] * 2) == 2


def test_app_copies_share_one_count(valkey):
    copies = [make_limiter(valkey, per_minute=5) for _ in range(2)]
    with ThreadPoolExecutor(max_workers=10) as pool:
        allowed = pool.map(
            lambda n: count_allowed(copies[n % 2], ["1.1.1.1"]), range(20)
        )
    assert sum(allowed) == 5


def test_every_counter_expires(valkey):
    make_limiter(valkey).check("1.1.1.1")
    keys = list(valkey.scan_iter(f"{rate_limit.KEY_PREFIX}*"))
    assert len(keys) == 2
    assert all(valkey.ttl(key) > 0 for key in keys)


def test_limit_still_works_when_valkey_is_down(broken_valkey, monkeypatch):
    limiter = make_limiter(broken_valkey)
    assert count_allowed(limiter, ["1.1.1.1"] * 5) == 3
    # Old counters are forgotten: only the daily one and the new minute are left.
    monkeypatch.setattr(rate_limit.time, "time", lambda: NOON + 60)
    assert count_allowed(limiter, ["1.1.1.1"]) == 1
    assert len(limiter.backup) == 2


class FakeGateway:
    def answer(self, question, later):
        return ChatResponse(
            request_id="1",
            answer="Hello",
            cache_status=CacheStatus.MISS,
            response_time_ms=1,
            net_cost_saved=0,
            region="us-east-1",
        )


def test_too_many_questions_returns_429(valkey):
    app.state.chat_gateway = FakeGateway()
    app.state.rate_limiter = make_limiter(valkey, per_minute=2)
    api = TestClient(app)

    def ask(forwarded):
        return api.post(
            "/v1/chat/completions",
            json={"question": "What is RAG?"},
            headers={"X-Forwarded-For": forwarded},
        )

    # The load balancer adds the last address. The first one is made up each time,
    # which must not help the visitor get around the limit.
    replies = [ask(f"9.9.9.{n}, 1.1.1.1") for n in range(3)]
    assert [reply.status_code for reply in replies] == [200, 200, 429]
    assert replies[2].json()["error"]["code"] == "too_many_requests"
    assert replies[2].headers["Retry-After"] == "60"
    assert ask("2.2.2.2").status_code == 200
