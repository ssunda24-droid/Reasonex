"""Turns text into numbers that represent its meaning, using Titan on Bedrock."""

import json

from botocore.client import BaseClient
from botocore.exceptions import ClientError

from app.contracts.schemas import EmbeddingResult
from app.inference.bedrock import AiError, to_our_error


class BedrockEmbedder:
    """The real Embedder from our contracts."""

    def __init__(self, client: BaseClient, model_id: str, dimensions: int) -> None:
        self.client = client
        self.model_id = model_id
        self.dimensions = dimensions  # how many numbers we want back

    def embed(self, text: str) -> EmbeddingResult:
        """Turn text into a list of numbers that represents its meaning."""
        # normalize makes every list the same length in space, so they compare fairly.
        request = {"inputText": text, "dimensions": self.dimensions, "normalize": True}
        try:
            response = self.client.invoke_model(
                modelId=self.model_id, body=json.dumps(request)
            )
        except ClientError as error:
            raise to_our_error(error) from error

        result = json.loads(response["body"].read())
        # Valkey cannot search a list of the wrong size, so stop here.
        if len(result["embedding"]) != self.dimensions:
            raise AiError("The embedding has the wrong size")
        return EmbeddingResult(
            vector=result["embedding"], input_tokens=result["inputTextTokenCount"]
        )