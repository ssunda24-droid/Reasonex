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

# Text that cannot be blank. Spaces at the start and end are removed.
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Contract(BaseModel):
    """Base for every shape below, so they all follow the same rules."""

    # frozen: fields cannot be reassigned. forbid: unknown fields are rejected.
    model_config = ConfigDict(frozen=True, extra="forbid")


class CacheStatus(StrEnum):
    """How a question was answered."""

    EXACT_HIT = "exact_hit"  # same question was saved before
    SEMANTIC_HIT = "semantic_hit"  # a question with the same meaning was saved
    MISS = "miss"  # nothing saved, so we asked the AI
    BYPASS = "bypass"  # not safe to save, so we skipped the cache


# ---------- Chat API ----------


class ChatRequest(Contract):
    """What the web page sends us."""

    # Length is checked in the API layer, because "too long" must return 413, not 422.
    # Language and AI model come from backend config, never from the user.
    question: NonEmptyText


class ChatResponse(Contract):
    """What we send back to the web page."""

    request_id: str  # unique ID, used to find this request in the logs
    answer: str
    cache_status: CacheStatus
    similarity_score: float | None = None  # only set for a semantic hit
    response_time_ms: float = Field(ge=0)  # ge=0 means it cannot be negative
    net_cost_saved: float  # estimate in US dollars, can be negative on a miss
    region: str  # AWS region that answered, such as us-east-1


# ---------- Cache ----------


class CacheScope(Contract):
    """Answers may only be reused when both values are the same."""

    ai_model: NonEmptyText
    language: NonEmptyText


class CacheEntry(Contract):
    """One saved answer. Stored in both Valkey and DynamoDB."""

    cache_id: NonEmptyText  # same question and scope always give the same ID
    scope: CacheScope
    question: NonEmptyText
    answer: NonEmptyText
    embedding: list[float]  # the question's meaning, as a list of numbers
    embedding_model: NonEmptyText  # model that created the embedding
    embedding_dimensions: int = Field(gt=0)  # how many numbers the embedding has
    created_at: AwareDatetime  # AwareDatetime means the time zone is required
    expires_at: AwareDatetime  # the answer must not be used after this time
    origin_region: NonEmptyText  # AWS region that first saved the answer

    # Runs after the fields are filled, to check that they agree with each other.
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
    """What the embedding model returns."""

    vector: list[float]
    input_tokens: int = Field(ge=0)  # used to work out the cost


class GenerationResult(Contract):
    """What the text model (the LLM) returns."""

    answer: NonEmptyText
    input_tokens: int = Field(ge=0)  # size of the question, used for the cost
    output_tokens: int = Field(ge=0)  # size of the answer, used for the cost


# ---------- Metrics ----------


class RequestMetric(Contract):
    """One record per chat request. Costs are estimates in US dollars."""

    request_id: str
    cache_status: CacheStatus
    cache_id: str | None = None  # the saved answer we used, if there was one
    similarity_score: float | None = None  # only set for a semantic hit
    response_time_ms: float = Field(ge=0)
    embedding_cost: float = Field(ge=0)  # what we paid for the embedding
    inference_cost: float = Field(ge=0)  # what we paid the LLM
    baseline_cost: float = Field(ge=0)  # what it would cost without a cache
    net_cost_saved: float  # baseline minus what we paid, can be negative on a miss
    region: str
    timestamp: AwareDatetime
