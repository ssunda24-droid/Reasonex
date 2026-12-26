"""Makes sure only one request does a job at a time, across all app copies."""

import secrets

from valkey import Valkey

KEY_PREFIX = "lock:"  # every lock's key starts with this

# Delete the lock only if it still holds our token. Valkey runs a script as one
# step, so nobody else can take the lock between the check and the delete.
RELEASE_SCRIPT = """
if redis.call("GET", KEYS[1]) == ARGV[1] then
    return redis.call("DEL", KEYS[1])
end
return 0
"""


class ValkeyLockManager:
    """The real LockManager from our contracts."""

    def __init__(self, client: Valkey) -> None:
        self.client = client

    def acquire(self, name: str, ttl_seconds: int) -> str | None:
        """Return a secret token, or None if someone else holds the lock."""
        token = secrets.token_hex(16)  # random, so nobody else can guess it
        # nx: only set it if it is not there yet. ex: remove it after this many
        # seconds, so a crashed app cannot hold the lock forever.
        got_lock = self.client.set(KEY_PREFIX + name, token, nx=True, ex=ttl_seconds)
        return token if got_lock else None

    def release(self, name: str, token: str) -> None:
        """Release the lock only if this token still owns it."""
        self.client.eval(RELEASE_SCRIPT, 1, KEY_PREFIX + name, token)