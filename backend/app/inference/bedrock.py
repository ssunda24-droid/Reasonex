"""Talks to Amazon Bedrock and asks the LLM for an answer."""

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import ClientError

from app.contracts.schemas import GenerationResult

MAX_ANSWER_TOKENS = 800  # stops one very long answer from costing too much

# AWS is busy or down for a moment. The user sees 503, "try again soon".
BUSY_ERRORS = {
    "ThrottlingException",
    "ServiceUnavailableException",
    "ModelNotReadyException",
}


class AiError(Exception):
    """Bedrock returned an error or an answer we cannot use. Becomes a 502."""


class AiTimeoutError(Exception):
    """The AI model took too long. Becomes a 504."""


def create_bedrock_client(region: str) -> BaseClient:
    """Connect to Bedrock in this region."""
    return boto3.client(
        "bedrock-runtime",
        region_name=region,
        config=Config(
            connect_timeout=2,
            read_timeout=15,  # writing an answer takes longer than reading a table
            # 3 attempts = the first try plus two retries, with growing waits.
            retries={"total_max_attempts": 3, "mode": "standard"},
        ),
    )


def to_our_error(error: ClientError) -> Exception:
    """Turn an AWS error into the one that gives the right status code."""
    code = error.response["Error"]["Code"]
    if code in BUSY_ERRORS:
        return error  # the shared handlers already turn this into a 503
    if code == "ModelTimeoutException":
        return AiTimeoutError("The AI model took too long")
    return AiError(f"Bedrock returned {code}")


class BedrockAnswerGenerator:
    """The real AnswerGenerator from our contracts."""

    def __init__(self, client: BaseClient, model_id: str) -> None:
        self.client = client
        self.model_id = model_id

    def generate(self, question: str, language: str) -> GenerationResult:
        """Ask the LLM to answer the question in this language."""
        # These are our rules for the LLM. The user's question is sent separately.
        rules = (
            "Answer the question clearly in at most 150 words. "
            f"Write in the language with this code: {language}."
        )
        try:
            response = self.client.converse(
                modelId=self.model_id,
                system=[{"text": rules}],
                messages=[{"role": "user", "content": [{"text": question}]}],
                # temperature 0 keeps answers steady instead of creative.
                inferenceConfig={"maxTokens": MAX_ANSWER_TOKENS, "temperature": 0},
            )
        except ClientError as error:
            raise to_our_error(error) from error

        # Anything else means the answer was cut off or blocked. We must not save it.
        if response["stopReason"] != "end_turn":
            raise AiError(f"The answer stopped early: {response['stopReason']}")

        # The answer can come in several parts, so join the text ones.
        parts = response["output"]["message"]["content"]
        answer = "".join(part.get("text", "") for part in parts).strip()
        if not answer:
            raise AiError("The answer was empty")

        return GenerationResult(
            answer=answer,
            input_tokens=response["usage"]["inputTokens"],
            output_tokens=response["usage"]["outputTokens"],
        )