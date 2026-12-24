"""What each module promises to provide. Real and mock versions both follow these."""

from collections.abc import Iterator
from typing import Protocol

from app.contracts.schemas import (
    CacheEntry,
    CacheMatch,
    CacheScope,
    EmbeddingResult,
    GenerationResult,
    RequestMetric,
)


class CacheStore(Protocol):
    """Valkey cache. Built by Member 1, also used by Member 2's rebuild."""

    def find_exact(self, scope: CacheScope, question: str) -> CacheEntry | None: ...

    def find_closest(
        self, scope: CacheScope, embedding: list[float]
    ) -> CacheMatch | None:
        """Return the closest unexpired entry. The caller applies the threshold."""
        ...

    def save(self, entry: CacheEntry) -> None:
        """Insert or replace by cache_id, and expire the entry at expires_at."""
        ...


class LockManager(Protocol):
    """Regional Valkey lock. Built by Member 1, also used by Member 2's rebuild."""

    def acquire(self, name: str, ttl_seconds: int) -> str | None:
        """Return a secret token, or None if someone else holds the lock."""
        ...

    def release(self, name: str, token: str) -> None:
        """Release the lock only if this token still owns it."""
        ...


class Embedder(Protocol):
    """Bedrock embeddings. Built by Member 1."""

    def embed(self, text: str) -> EmbeddingResult: ...


class AnswerGenerator(Protocol):
    """Bedrock text model. Built by Member 1."""

    def generate(self, question: str, language: str) -> GenerationResult: ...


class CacheRepository(Protocol):
    """DynamoDB storage for answers. Built by Member 2."""

    def save(self, entry: CacheEntry) -> None: ...

    def list_entries(self) -> Iterator[CacheEntry]:
        """Yield every saved entry. The rebuild skips expired or incompatible ones."""
        ...


class MetricsRecorder(Protocol):
    """DynamoDB storage for request metrics. Built by Member 2."""

    def record(self, metric: RequestMetric) -> None: ...
