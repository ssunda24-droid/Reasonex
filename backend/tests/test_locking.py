"""These tests use the real Valkey from docker compose."""

import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from valkey import Valkey
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.cache.locking import ValkeyLockManager


@pytest.fixture
def locks() -> ValkeyLockManager:
    client = Valkey(host="localhost", port=6379, socket_connect_timeout=1)
    try:
        client.ping()
    except ValkeyConnectionError:
        pytest.skip("Valkey is not running. Start it with: docker compose up -d --wait")
    return ValkeyLockManager(client)


@pytest.fixture
def name() -> str:
    # A new lock name for each test, so tests never block each other.
    return f"test-{uuid4()}"


def test_only_one_of_ten_requests_gets_the_lock(locks, name):
    # Ten threads ask for the same lock at the same moment.
    with ThreadPoolExecutor(max_workers=10) as pool:
        tokens = list(pool.map(lambda _: locks.acquire(name, 30), range(10)))
    assert len([token for token in tokens if token is not None]) == 1


def test_lock_can_be_taken_again_after_release(locks, name):
    token = locks.acquire(name, 30)
    locks.release(name, token)
    assert locks.acquire(name, 30) is not None


def test_wrong_token_cannot_release_the_lock(locks, name):
    locks.acquire(name, 30)
    locks.release(name, "wrong-token")
    assert locks.acquire(name, 30) is None


def test_lock_ends_by_itself(locks, name):
    # This is what saves us if the app crashes before releasing the lock.
    locks.acquire(name, 1)
    time.sleep(1.2)
    assert locks.acquire(name, 30) is not None