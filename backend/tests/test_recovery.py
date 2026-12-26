"""Uses fakes for DynamoDB, Valkey and the lock, so nothing needs to be running."""

from datetime import UTC, datetime, timedelta

import pytest
from test_contracts import make_entry
from valkey.exceptions import ConnectionError as ValkeyConnectionError
from valkey.exceptions import TimeoutError as ValkeyTimeoutError

from app.recovery.rebuild import RebuildAlreadyRunningError, ValkeyCacheRebuilder


class FakeRepository:
    def __init__(self, *entries):
        self.entries = entries

    def list_entries(self):
        yield from self.entries


class FakeStore:
    def __init__(self, broken_id=None):
        self.saved = {}
        self.broken_id = broken_id

    def save(self, entry):
        if entry.cache_id == self.broken_id:
            raise ConnectionError("Valkey write failed")
        self.saved[entry.cache_id] = entry


class FakeLocks:
    def __init__(self):
        self.held = {}

    def acquire(self, name, ttl_seconds):
        if name in self.held:
            return None
        self.held[name] = "token"
        return "token"

    def release(self, name, token):
        if self.held.get(name) == token:
            del self.held[name]


def make_rebuilder(repository, store, locks=None):
    return ValkeyCacheRebuilder(
        repository=repository,
        store=store,
        locks=locks or FakeLocks(),
        region="us-west-2",
        embedding_model="embed-1",
        embedding_dimensions=3,
    )


def counts(result):
    return result.restored, result.skipped, result.failed


def test_entry_is_restored_unchanged():
    # Same embedding means no new AI call; same expires_at keeps the time left.
    entry = make_entry()
    store = FakeStore()
    result = make_rebuilder(FakeRepository(entry), store).rebuild()
    assert store.saved == {"abc": entry}
    assert counts(result) == (1, 0, 0)
    assert result.region == "us-west-2"


def test_expired_and_incompatible_entries_are_skipped():
    now = datetime.now(UTC)
    repository = FakeRepository(
        make_entry(cache_id="good"),
        make_entry(
            cache_id="expired",
            created_at=now - timedelta(hours=2),
            expires_at=now - timedelta(seconds=1),
        ),
        make_entry(cache_id="other-model", embedding_model="embed-2"),
        make_entry(cache_id="other-size", embedding=[0.1], embedding_dimensions=1),
    )
    store = FakeStore()
    assert counts(make_rebuilder(repository, store).rebuild()) == (1, 3, 0)
    assert list(store.saved) == ["good"]


def test_running_twice_makes_no_duplicates():
    store = FakeStore()
    rebuilder = make_rebuilder(
        FakeRepository(make_entry(cache_id="a"), make_entry(cache_id="b")), store
    )
    assert counts(rebuilder.rebuild()) == (2, 0, 0)
    assert counts(rebuilder.rebuild()) == (2, 0, 0)
    assert list(store.saved) == ["a", "b"]


def test_one_failed_write_does_not_stop_the_rest(caplog):
    repository = FakeRepository(
        make_entry(cache_id="a"), make_entry(cache_id="b"), make_entry(cache_id="c")
    )
    store = FakeStore(broken_id="b")
    assert counts(make_rebuilder(repository, store).rebuild()) == (2, 0, 1)
    assert list(store.saved) == ["a", "c"]
    assert "Could not restore cache entry b" in caplog.text


@pytest.mark.parametrize("error", [ValkeyConnectionError, ValkeyTimeoutError])
def test_rebuild_stops_when_valkey_stops_answering(error):
    class StoreThatStops(FakeStore):
        attempts = 0

        def save(self, entry):
            self.attempts += 1
            raise error("Valkey is down")

    store, locks = StoreThatStops(), FakeLocks()
    repository = FakeRepository(make_entry(cache_id="a"), make_entry(cache_id="b"))
    with pytest.raises(error):
        make_rebuilder(repository, store, locks).rebuild()
    assert store.attempts == 1  # did not wait for every remaining answer
    assert locks.held == {}


def test_second_rebuild_at_the_same_time_is_refused():
    locks = FakeLocks()
    first_store, second_store = FakeStore(), FakeStore()
    second = make_rebuilder(FakeRepository(make_entry()), second_store, locks)

    class RepositoryThatStartsAnotherRebuild:
        def list_entries(self):
            with pytest.raises(RebuildAlreadyRunningError):
                second.rebuild()
            yield make_entry()

    first = make_rebuilder(RepositoryThatStartsAnotherRebuild(), first_store, locks)
    assert counts(first.rebuild()) == (1, 0, 0)  # the first one is not disturbed
    assert second_store.saved == {}
    assert counts(second.rebuild()) == (1, 0, 0)  # allowed once the first ends


def test_lock_is_released_when_dynamodb_fails():
    class BrokenRepository:
        def list_entries(self):
            raise TimeoutError("DynamoDB took too long")

    locks = FakeLocks()
    with pytest.raises(TimeoutError):
        make_rebuilder(BrokenRepository(), FakeStore(), locks).rebuild()
    assert locks.held == {}


def test_failed_lock_release_keeps_the_result(caplog):
    class LocksThatCannotRelease(FakeLocks):
        def release(self, name, token):
            raise ConnectionError("Valkey is down")

    rebuilder = make_rebuilder(
        FakeRepository(make_entry()), FakeStore(), LocksThatCannotRelease()
    )
    assert counts(rebuilder.rebuild()) == (1, 0, 0)
    assert "Could not release the rebuild lock" in caplog.text
