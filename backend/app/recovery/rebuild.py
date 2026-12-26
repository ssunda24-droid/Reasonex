"""Refills this region's Valkey from the answers saved in DynamoDB."""

import logging
import time
from datetime import UTC, datetime

from valkey.exceptions import ConnectionError as ValkeyConnectionError
from valkey.exceptions import TimeoutError as ValkeyTimeoutError

from app.contracts.interfaces import CacheRepository, CacheStore, LockManager
from app.contracts.schemas import RebuildResult

logger = logging.getLogger(__name__)

LOCK_NAME = "cache-rebuild"
# shortcut: a rebuild longer than this could overlap with a second one. That is
# wasteful but harmless, because saving is by cache_id. Renew the lock if it happens.
LOCK_SECONDS = 300


class RebuildAlreadyRunningError(Exception):
    """Another app copy in this region is rebuilding. The API returns 409."""


class ValkeyCacheRebuilder:
    """Implements CacheRebuilder. It has no Bedrock client, so it cannot call the AI."""

    def __init__(
        self,
        repository: CacheRepository,
        store: CacheStore,
        locks: LockManager,
        region: str,
        embedding_model: str,
        embedding_dimensions: int,
    ) -> None:
        self._repository = repository
        self._store = store
        self._locks = locks
        self._region = region
        self._embedding_type = (embedding_model, embedding_dimensions)

    def rebuild(self) -> RebuildResult:
        token = self._locks.acquire(LOCK_NAME, LOCK_SECONDS)
        if token is None:
            raise RebuildAlreadyRunningError("A cache rebuild is already running")
        try:
            return self._restore_entries()
        finally:
            try:
                self._locks.release(LOCK_NAME, token)
            except Exception:
                # The lock ends by itself, so this must not hide the real result.
                logger.exception("Could not release the rebuild lock")

    def _restore_entries(self) -> RebuildResult:
        started = time.perf_counter()
        restored = skipped = failed = 0

        for entry in self._repository.list_entries():
            # DynamoDB can take days to delete expired items, so check here too.
            expired = entry.expires_at <= datetime.now(UTC)
            # Numbers from another embedding model cannot be compared with ours.
            embedding_type = (entry.embedding_model, entry.embedding_dimensions)
            if expired or embedding_type != self._embedding_type:
                skipped += 1
                continue
            try:
                # Unchanged entry: it keeps its original expires_at, and the same
                # cache_id replaces any existing copy.
                self._store.save(entry)
                restored += 1
            except ValkeyConnectionError, ValkeyTimeoutError:
                # Valkey is gone, so waiting for every other answer is pointless.
                # The API returns 503, and running the rebuild again is safe.
                raise
            except Exception:
                # One failed write must not stop the others being restored.
                logger.exception("Could not restore cache entry %s", entry.cache_id)
                failed += 1

        result = RebuildResult(
            region=self._region,
            restored=restored,
            skipped=skipped,
            failed=failed,
            duration_ms=(time.perf_counter() - started) * 1000,
        )
        logger.info("Cache rebuild finished: %s", result)
        return result
