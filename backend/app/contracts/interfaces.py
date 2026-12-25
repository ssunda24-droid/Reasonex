"""What each module promises to provide. Real and mock versions both follow these.

A Protocol lists the functions a class must have. "..." means there is no logic here:
the owner writes the real code in their own module.
"""

from collections.abc import Iterator
from typing import Protocol

from app.contracts.schemas import (
    CacheEntry,
    CacheMatch,
    CacheScope,
    EmbeddingResult,
    FailureSwitchState,
    GenerationResult,
    MetricsTotals,
    RebuildResult,
    RequestMetric,
)


class CacheStore(Protocol):
    """Valkey cache. Built by Member 1, also used by Member 2's rebuild."""

    def find_exact(self, scope: CacheScope, question: str) -> CacheEntry | None:
        """Return the answer saved for this same question, or None."""
        ...

    def find_closest(
        self, scope: CacheScope, embedding: list[float]
    ) -> CacheMatch | None:
        """Return the closest unexpired entry. The caller applies the threshold."""
        ...

    def save(self, entry: CacheEntry) -> None:
        """Insert or replace by cache_id, and expire the entry at expires_at."""
        ...


class LockManager(Protocol):
    """Regional Valkey lock, so only one request does a job at a time.

    Built by Member 1, also used by Member 2's rebuild.
    """

    def acquire(self, name: str, ttl_seconds: int) -> str | None:
        """Return a secret token, or None if someone else holds the lock.

        The lock ends by itself after ttl_seconds, in case the app crashes.
        """
        ...

    def release(self, name: str, token: str) -> None:
        """Release the lock only if this token still owns it."""
        ...


class Embedder(Protocol):
    """Bedrock embeddings. Built by Member 1."""

    def embed(self, text: str) -> EmbeddingResult:
        """Turn text into a list of numbers that represents its meaning."""
        ...


class AnswerGenerator(Protocol):
    """Bedrock text model (the LLM). Built by Member 1."""

    def generate(self, question: str, language: str) -> GenerationResult:
        """Ask the LLM to answer the question in this language."""
        ...


class CacheRepository(Protocol):
    """DynamoDB storage for answers. Built by Member 2."""

    def save(self, entry: CacheEntry) -> None:
        """Store the answer permanently. Saving it twice must not create a copy."""
        ...

    def list_entries(self) -> Iterator[CacheEntry]:
        """Yield every saved entry. The rebuild skips expired or incompatible ones."""
        ...


class MetricsRecorder(Protocol):
    """DynamoDB storage for request metrics. Built by Member 2."""

    def record(self, metric: RequestMetric) -> None:
        """Save the result of one chat request, for the totals on the page."""
        ...


class MetricsReader(Protocol):
    """Adds up the saved request metrics. Built by Member 2."""

    def totals(self) -> MetricsTotals:
        """Return totals for both regions, counting each request only once."""
        ...


class CacheRebuilder(Protocol):
    """Reloads this region's Valkey from DynamoDB. Built by Member 2."""

    def rebuild(self) -> RebuildResult:
        """Restore valid entries without calling Bedrock. Safe to run twice.

        Raises an error that becomes a 409 if a rebuild is already running.
        """
        ...


class FailureSwitch(Protocol):
    """This region's failure switch. Storage built by Member 2, used by Member 3."""

    def is_enabled(self) -> bool:
        """Return True if this region should act as if it is down."""
        ...

    def set_enabled(self, enabled: bool) -> FailureSwitchState:
        """Turn the switch on or off for every app copy in this region only."""
        ...
