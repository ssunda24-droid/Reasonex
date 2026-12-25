"""Saves answers in Valkey and finds them again."""

import logging
import struct
from datetime import UTC, datetime

from pydantic import ValidationError
from valkey import Valkey
from valkey.exceptions import ResponseError

from app.cache.matching import make_cache_id, make_hash
from app.contracts.schemas import CacheEntry, CacheMatch, CacheScope
from app.core.config import Settings

logger = logging.getLogger(__name__)

KEY_PREFIX = "answer:"  # every saved answer's key starts with this


def connect(settings: Settings) -> Valkey:
    """Open the connection to Valkey. Give up quickly if it does not reply."""
    return Valkey(
        host=settings.valkey_host,
        port=settings.valkey_port,
        ssl=settings.valkey_tls,
        socket_connect_timeout=1,
        socket_timeout=2,
    )


def to_bytes(embedding: list[float]) -> bytes:
    """Pack the numbers into the format Valkey needs for vector search."""
    return struct.pack(f"<{len(embedding)}f", *embedding)


def read_entry(data: bytes | None) -> CacheEntry | None:
    """Turn saved data back into an entry. Return None if we must not use it."""
    if data is None:
        return None
    try:
        entry = CacheEntry.model_validate_json(data)
    except ValidationError:
        # Saved by an older version of our code, so treat it as not found.
        logger.warning("Ignored a saved answer that has an old or broken format")
        return None
    return entry if entry.expires_at > datetime.now(UTC) else None


class ValkeyCacheStore:
    """The real CacheStore from our contracts."""

    def __init__(self, client: Valkey, embedding_model: str, dimensions: int) -> None:
        self.client = client
        self.embedding_model = embedding_model
        self.dimensions = dimensions
        self.index_name = f"answers-{dimensions}"

    def create_index(self) -> None:
        """Create the search index. Safe to call every time the app starts."""
        try:
            self.client.execute_command(
                "FT.CREATE", self.index_name,
                "ON", "HASH", "PREFIX", "1", KEY_PREFIX,
                "SCHEMA",
                "scope", "TAG",  # used to filter by AI model and language
                "embedding", "VECTOR", "FLAT", "6",  # 6 = number of values below
                "TYPE", "FLOAT32",
                "DIM", self.dimensions,
                "DISTANCE_METRIC", "COSINE",
            )  # fmt: skip
        except ResponseError as error:
            # Another app copy may have created it first, which is fine.
            if "already exists" not in str(error):
                raise

    def find_exact(self, scope: CacheScope, question: str) -> CacheEntry | None:
        """Return the answer saved for this same question, or None."""
        key = KEY_PREFIX + make_cache_id(scope, question)
        return read_entry(self.client.hget(key, "entry"))

    def find_closest(
        self, scope: CacheScope, embedding: list[float]
    ) -> CacheMatch | None:
        """Return the closest unexpired entry. The caller applies the threshold."""
        # First keep only the same scope, then find the 1 nearest embedding (KNN 1).
        tag = self._scope_tag(scope, self.embedding_model)
        query = f"@scope:{{{tag}}}=>[KNN 1 @embedding $vector AS distance]"
        try:
            reply = self.client.execute_command(
                "FT.SEARCH", self.index_name, query,
                "PARAMS", "2", "vector", to_bytes(embedding),
                "RETURN", "2", "entry", "distance",
                "DIALECT", "2",
            )  # fmt: skip
        except ResponseError as error:
            if "not found" not in str(error):
                raise
            # Valkey lost its data, and the index with it. Create the index again and
            # count this as a miss. Valkey adds the saved answers to it by itself.
            logger.warning("The search index was missing, so we created it again")
            self.create_index()
            return None

        # The reply is [count, key, [name, value, name, value]].
        if reply[0] == 0:
            return None
        names_and_values = reply[2]
        fields = dict(zip(names_and_values[::2], names_and_values[1::2], strict=True))
        entry = read_entry(fields.get(b"entry"))
        if entry is None:
            return None
        # Valkey gives a distance (0 = same), so turn it into a similarity (1 = same).
        return CacheMatch(entry=entry, similarity_score=1 - float(fields[b"distance"]))

    def save(self, entry: CacheEntry) -> None:
        """Insert or replace by cache_id, and expire the entry at expires_at."""
        key = KEY_PREFIX + entry.cache_id
        # A transaction does both steps together, so no answer is left without an expiry.
        with self.client.pipeline(transaction=True) as steps:
            steps.hset(
                key,
                mapping={
                    "entry": entry.model_dump_json(),
                    "scope": self._scope_tag(entry.scope, entry.embedding_model),
                    "embedding": to_bytes(entry.embedding),
                },
            )
            steps.expireat(key, entry.expires_at)
            steps.execute()

    def _scope_tag(self, scope: CacheScope, embedding_model: str) -> str:
        # Embeddings from different models cannot be compared, so include the model.
        return make_hash(scope.ai_model, scope.language, embedding_model)
