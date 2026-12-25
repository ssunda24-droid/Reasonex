"""These tests use a fake Bedrock, so they are free and need no AWS account."""

import io
import json

import pytest
from botocore.exceptions import ClientError, ReadTimeoutError
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import add_exception_handlers
from app.inference.bedrock import AiError, AiTimeoutError, BedrockAnswerGenerator
from app.inference.embeddings import BedrockEmbedder


class FakeBedrock:
    """Returns the reply we choose, or raises it if it is an error."""

    def __init__(self, reply):
        self.reply = reply
        self.request = None  # what our code sent, so tests can check it

    def _answer(self, **request):
        self.request = request
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply

    converse = _answer
    invoke_model = _answer


def llm_reply(text="RAG adds search to an LLM.", stop_reason="end_turn"):
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": stop_reason,
        "usage": {"inputTokens": 12, "outputTokens": 9},
    }


def titan_reply(vector):
    body = json.dumps({"embedding": vector, "inputTextTokenCount": 4})
    return {"body": io.BytesIO(body.encode())}


def aws_error(code):
    return ClientError({"Error": {"Code": code, "Message": "secret detail"}}, "Converse")


def test_llm_returns_the_answer_and_token_counts():
    client = FakeBedrock(llm_reply())
    result = BedrockAnswerGenerator(client, "model-1").generate("What is RAG?", "en")
    assert result.answer == "RAG adds search to an LLM."
    assert (result.input_tokens, result.output_tokens) == (12, 9)
    assert client.request["modelId"] == "model-1"
    assert client.request["messages"][0]["content"][0]["text"] == "What is RAG?"


@pytest.mark.parametrize(
    "reply",
    [
        llm_reply(stop_reason="max_tokens"),  # cut off in the middle
        llm_reply(stop_reason="content_filtered"),  # blocked
        llm_reply(text="  "),  # empty
    ],
)
def test_answers_we_cannot_use_are_refused(reply):
    with pytest.raises(AiError):
        BedrockAnswerGenerator(FakeBedrock(reply), "model-1").generate("Hi", "en")


def test_embedding_returns_the_numbers_and_token_count():
    client = FakeBedrock(titan_reply([0.1, 0.2, 0.3]))
    result = BedrockEmbedder(client, "titan", 3).embed("What is RAG?")
    assert result.vector == [0.1, 0.2, 0.3]
    assert result.input_tokens == 4
    assert json.loads(client.request["body"])["dimensions"] == 3


def test_embedding_with_the_wrong_size_is_refused():
    client = FakeBedrock(titan_reply([0.1, 0.2]))
    with pytest.raises(AiError):
        BedrockEmbedder(client, "titan", 3).embed("What is RAG?")


@pytest.mark.parametrize(
    ("problem", "status"),
    [
        (aws_error("AccessDeniedException"), 502),
        (aws_error("ThrottlingException"), 503),
        (aws_error("ModelTimeoutException"), 504),
        (ReadTimeoutError(endpoint_url="bedrock"), 504),
    ],
)
def test_bedrock_problems_give_the_right_status_code(problem, status):
    # A tiny app with one address that asks the LLM.
    app = FastAPI()
    add_exception_handlers(app)
    generator = BedrockAnswerGenerator(FakeBedrock(problem), "model-1")
    app.get("/ask")(lambda: generator.generate("Hi", "en"))

    response = TestClient(app, raise_server_exceptions=False).get("/ask")
    assert response.status_code == status
    assert "secret detail" not in response.text  # never show AWS details


def test_embedding_errors_are_handled_too():
    with pytest.raises(AiTimeoutError):
        BedrockEmbedder(
            FakeBedrock(aws_error("ModelTimeoutException")), "titan", 3
        ).embed("Hi")