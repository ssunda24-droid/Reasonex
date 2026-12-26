"""Limits how many questions people can ask, so nobody can run up our AWS bill."""

import logging
import threading
import time
from collections import Counter

from fastapi import Request
from valkey import Valkey
from valkey.exceptions import ValkeyError

from app.core.config import Settings

logger = logging.getLogger(__name__)

KEY_PREFIX = "limit:"  # every counter's key starts with this
MINUTE = 60
DAY = 86_400


class TooManyRequestsError(Exception):
    """The limit is reached. Becomes a 429."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Try again in {retry_after} seconds")
        self.retry_after = retry_after  # seconds until the count starts again


class RateLimiter:
    """Counts questions in Valkey, so all app copies in a region share one count."""

    def __init__(self, client: Valkey, settings: Settings) -> None:
        self.client = client
        self.per_minute = settings.questions_per_minute
        self.per_day = settings.questions_per_day
        # Used only while Valkey is down. Each app copy then counts by itself.
        self.backup: Counter[tuple[str, int]] = Counter()
        self.backup_guard = threading.Lock()  # one thread at a time may count

    def check(self, visitor: str) -> None:
        """Count one question. Raise an error if there have been too many."""
        # The visitor comes first, so blocked questions do not use up the daily limit.
        self._check_one(f"visitor:{visitor}", self.per_minute, MINUTE)
        self._check_one("everyone", self.per_day, DAY)

    def _check_one(self, name: str, limit: int, seconds: int) -> None:
        now = int(time.time())
        # The end of this minute, or of this day in UTC. Then we count from 0 again.
        ends_at = now - now % seconds + seconds
        try:
            count = self._count(name, ends_at)
        except ValkeyError:
            logger.exception("Valkey failed, so this app copy counts by itself")
            count = self._count_in_memory(name, ends_at, now)
        if count > limit:
            raise TooManyRequestsError(retry_after=ends_at - now)

    def _count(self, name: str, ends_at: int) -> int:
        key = f"{KEY_PREFIX}{name}:{ends_at}"
        # Both steps happen together, so no counter is left without an expiry.
        with self.client.pipeline(transaction=True) as steps:
            steps.incr(key)
            steps.expireat(key, ends_at)
            return steps.execute()[0]

    def _count_in_memory(self, name: str, ends_at: int, now: int) -> int:
        with self.backup_guard:
            # Forget old counters, so they do not fill up the memory.
            for old in [key for key in self.backup if key[1] <= now]:
                del self.backup[old]
            self.backup[name, ends_at] += 1
            return self.backup[name, ends_at]


def find_visitor(request: Request) -> str:
    """Return the visitor's IP address."""
    # On AWS every request comes from the load balancer, which adds the visitor's
    # address at the end of this header. Anything before it could be made up.
    forwarded = ",".join(request.headers.getlist("X-Forwarded-For"))
    address = forwarded.split(",")[-1].strip()
    if address:
        return address
    return request.client.host if request.client else "unknown"


def limit_questions(request: Request) -> None:
    """Runs before each question."""
    request.app.state.rate_limiter.check(find_visitor(request))
