"""Data shapes shared by all three members. Change only after team agreement."""

from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Contract(BaseModel):
    """Base for all contracts: read-only, and unknown fields are rejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class CacheStatus(StrEnum):
    EXACT_HIT = "exact_hit"
    SEMANTIC_HIT = "semantic_hit"
    MISS = "miss"
    BYPASS = "bypass"


# ---------- Chat API ----------


class ChatRequest(Contract):
    # Length is checked in the API layer, because "too long" must return 413, not 422.
    # Language and AI model come from backend config, never from the user.
    question: NonEmptyText


class ChatResponse(Contract):
    request_id: str
    answer: str
    cache_status: CacheStatus
    similarity_score: float | None = None  # only set for a semantic hit
    response_time_ms: float = Field(ge=0)
    net_cost_saved: float  # estimate in US dollars, can be negative on a miss
    region: str


# ---------- Cache ----------


class CacheScope(Contract):
    """Answers may only be reused when both values are the same."""

    ai_model: NonEmptyText
    language: NonEmptyText


class CacheEntry(Contract):
    """One saved answer. Stored in both Valkey and DynamoDB."""

    cache_id: NonEmptyText
    scope: CacheScope
    question: NonEmptyText
    answer: NonEmptyText
    embedding: list[float]
    embedding_model: NonEmptyText
    embedding_dimensions: int = Field(gt=0)
    created_at: AwareDatetime
    expires_at: AwareDatetime
    origin_region: NonEmptyText

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        if len(self.embedding) != self.embedding_dimensions:
            raise ValueError("embedding length must equal embedding_dimensions")
        if self.expires_at <= self.created_at:
            raise ValueError("expires_at must be after created_at")
        return self


class CacheMatch(Contract):
    """The closest saved question and how similar it is (1.0 = same meaning)."""

    entry: CacheEntry
    similarity_score: float


# ---------- AI results ----------


class EmbeddingResult(Contract):
    vector: list[float]
    input_tokens: int = Field(ge=0)


class GenerationResult(Contract):
    answer: NonEmptyText
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)


# ---------- Metrics ----------


class RequestMetric(Contract):
    """One record per chat request. Costs are estimates in US dollars."""

    request_id: str
    cache_status: CacheStatus
    cache_id: str | None = None
    similarity_score: float | None = None
    response_time_ms: float = Field(ge=0)
    embedding_cost: float = Field(ge=0)
    inference_cost: float = Field(ge=0)
    baseline_cost: float = Field(ge=0)
    net_cost_saved: float  # can be negative: a miss still pays for an embedding
    region: str
    timestamp: AwareDatetime
