"""All settings in one place. Values come from environment variables or .env."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Read the .env file in the main reasonex folder. AWS uses real variables instead.
    # Startup errors must not print the values, because one of them is the admin key.
    model_config = SettingsConfigDict(
        env_file="../.env", extra="ignore", hide_input_in_errors=True
    )

    # ---------- AWS ----------
    aws_region: str = "us-east-1"

    # ---------- Admin ----------
    admin_key: str = Field(min_length=1)  # no default, so the app stops without it

    # ---------- AI models (must be the same in both regions) ----------
    embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    embedding_dimensions: int = 1024  # how many numbers are in each embedding
    text_model_id: str  # no default, so the app stops if we forget to set it
    answer_language: str = "en"

    # ---------- AI prices, in US dollars per one million tokens ----------
    # Only used to estimate savings. Check them at aws.amazon.com/bedrock/pricing.
    text_input_price: float = Field(default=0.33, ge=0)
    text_output_price: float = Field(default=2.75, ge=0)
    embedding_price: float = Field(default=0.02, ge=0)

    # ---------- Valkey ----------
    valkey_host: str = "localhost"
    valkey_port: int = 6379
    valkey_tls: bool = False  # True on AWS, to encrypt the connection

    # ---------- DynamoDB ----------
    dynamodb_table_name: str = "reasonex"
    dynamodb_endpoint_url: str | None = None  # only set for the local copy

    # ---------- Cache rules ----------
    # How similar two questions must be to share an answer (1.0 = same meaning).
    # benchmarks/accuracy.py measures this. See docs/EVALUATION.md before changing it.
    similarity_threshold: float = Field(default=0.85, ge=0, le=1)
    cache_ttl_seconds: int = Field(default=86_400, gt=0)  # keep answers for 1 day
    max_question_length: int = Field(default=2_000, gt=0)  # longer returns 413

    # ---------- Rate limit (over the limit returns 429) ----------
    questions_per_minute: int = Field(default=10, gt=0)  # for each visitor
    questions_per_day: int = Field(default=200, gt=0)  # everyone, in this region


class WebSettings(BaseSettings):
    """Separate, because the app needs this before it starts. Nothing is required."""

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    # Browsers may only call us from these addresses. On AWS, use the Amplify one:
    # ALLOWED_ORIGINS=["https://example.amplifyapp.com"]
    allowed_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    """Read the settings once, then reuse them."""
    return Settings()
