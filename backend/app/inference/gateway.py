"""Joins everything together: safety, cache, lock, LLM, then save."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from valkey.exceptions import ValkeyError

from app.analytics.costs import embedding_cost, guess_llm_cost, llm_cost
from app.cache.matching import has_different_meaning, make_cache_id
from app.cache.safety import is_safe_to_cache
from app.contracts.interfaces import (
    AnswerGenerator,
    CacheRepository,
    CacheStore,
    Embedder,
    LockManager,
    MetricsRecorder,
)
from app.contracts.schemas import (
    CacheEntry,
    CacheScope,
    CacheStatus,
    ChatResponse,
    RequestMetric,
)
from app.core.config import Settings
from app.inference.bedrock import AiError, AiTimeoutError

logger = logging.getLogger(__name__)

# Longer than the slowest LLM call with its retries, so the lock does not end early.
LOCK_SECONDS = 60
WAIT_SECONDS = 20  # how long a request waits for another one's answer
CHECK_AGAIN_SECONDS = 0.1  # how often a waiting request looks for the answer


class QuestionTooLongError(Exception):
    """The question is over the limit. Becomes a 413."""


def run_now(task: Callable, *values) -> None:
    task(*values)


@dataclass
class Result:
    """What happened to one question, before we turn it into a response."""

    status: CacheStatus
    answer: str
    cache_id: str | None = None
    similarity_score: float | None = None
    embedding_cost: float = 0
    inference_cost: float = 0  # what we paid the LLM
    baseline_cost: float = 0  # what the LLM costs without a cache
    new_entry: CacheEntry | None = None  # still has to be saved in DynamoDB


class ChatGateway:
    """Answers one question, from the cache if possible."""

    def __init__(
        self,
        settings: Settings,
        store: CacheStore,
        locks: LockManager,
        embedder: Embedder,
        generator: AnswerGenerator,
        repository: CacheRepository,
        recorder: MetricsRecorder,
    ) -> None:
        self.settings = settings
        self.store = store
        self.locks = locks
        self.embedder = embedder
        self.generator = generator
        self.repository = repository
        self.recorder = recorder
        # Answers are only shared within the same AI model and language.
        self.scope = CacheScope(
            ai_model=settings.text_model_id, language=settings.answer_language
        )

    def answer(self, question: str, later: Callable = run_now) -> ChatResponse:
        """Answer the question and record what happened.

        The API passes a "later" that runs the DynamoDB saves after the reply, so
        a slow DynamoDB does not keep the user waiting.
        """
        if len(question) > self.settings.max_question_length:
            raise QuestionTooLongError
        started = time.perf_counter()

        if is_safe_to_cache(question, self.scope.language):
            try:
                result = self._answer_with_cache(question)
            except ValkeyError:
                # Valkey is down. Skip the cache, so the user still gets an answer.
                logger.exception("Valkey failed, so we skipped the cache")
                result = self._ask_llm(question, CacheStatus.BYPASS)
        else:
            result = self._ask_llm(question, CacheStatus.BYPASS)

        response = ChatResponse(
            request_id=str(uuid4()),
            answer=result.answer,
            cache_status=result.status,
            similarity_score=result.similarity_score,
            response_time_ms=(time.perf_counter() - started) * 1000,
            # What it costs without a cache, minus what we really paid.
            net_cost_saved=result.baseline_cost
            - result.inference_cost
            - result.embedding_cost,
            region=self.settings.aws_region,
        )
        later(self._save_permanently, response, result)
        return response

    def _answer_with_cache(self, question: str) -> Result:
        # 1. The same question was asked before. This is free: no AI at all.
        entry = self.store.find_exact(self.scope, question)
        if entry:
            return self._hit(CacheStatus.EXACT_HIT, entry, question)

        # 2. A question with the same meaning was asked before.
        embedding = self.embedder.embed(question)
        paid = embedding_cost(self.settings, embedding.input_tokens)
        match = self.store.find_closest(self.scope, embedding.vector)
        if (
            match
            and match.similarity_score >= self.settings.similarity_threshold
            # "S3 to EC2" and "EC2 to S3" look alike, but need different answers.
            and not has_different_meaning(question, match.entry.question)
        ):
            result = self._hit(CacheStatus.SEMANTIC_HIT, match.entry, question)
            result.similarity_score = match.similarity_score
            result.embedding_cost = paid
            return result

        # 3. Nothing is saved, so ask the LLM. Only one request at a time does this.
        result = self._ask_llm_once(question, embedding.vector)
        result.embedding_cost = paid
        return result

    def _ask_llm_once(self, question: str, vector: list[float]) -> Result:
        """Ask the LLM, or wait for another request that is already asking."""
        cache_id = make_cache_id(self.scope, question)
        give_up_at = time.monotonic() + WAIT_SECONDS

        token = self.locks.acquire(cache_id, LOCK_SECONDS)
        had_to_wait = token is None
        while token is None:
            # Someone else is asking the LLM. Wait, then look for their answer.
            if time.monotonic() > give_up_at:
                raise AiTimeoutError("Waited too long for another request's answer")
            time.sleep(CHECK_AGAIN_SECONDS)
            entry = self.store.find_exact(self.scope, question)
            if entry:
                return self._hit(CacheStatus.EXACT_HIT, entry, question)
            token = self.locks.acquire(cache_id, LOCK_SECONDS)

        try:
            # The answer may have been saved just before we got the lock.
            entry = self.store.find_exact(self.scope, question)
            if entry:
                return self._hit(CacheStatus.EXACT_HIT, entry, question)
            if had_to_wait:
                # Fail together. Otherwise every waiting request would try the LLM
                # in turn, and the last one would wait for all of them.
                raise AiError("The request we waited for got no answer")

            result = self._ask_llm(question, CacheStatus.MISS)
            entry = self._make_entry(cache_id, question, result.answer, vector)
            result.cache_id = cache_id
            result.new_entry = entry
            # Save to Valkey before the lock is released, so waiting requests find it.
            self._save_to_valkey(entry)
        finally:
            self._release(cache_id, token)
        return result

    def _ask_llm(self, question: str, status: CacheStatus) -> Result:
        reply = self.generator.generate(question, self.scope.language)
        paid = llm_cost(self.settings, reply.input_tokens, reply.output_tokens)
        # We paid the LLM, so nothing was saved: both costs are the same.
        return Result(status, reply.answer, inference_cost=paid, baseline_cost=paid)

    def _hit(self, status: CacheStatus, entry: CacheEntry, question: str) -> Result:
        return Result(
            status,
            entry.answer,
            cache_id=entry.cache_id,
            baseline_cost=guess_llm_cost(self.settings, question, entry.answer),
        )

    def _make_entry(
        self, cache_id: str, question: str, answer: str, vector: list[float]
    ) -> CacheEntry:
        now = datetime.now(UTC)
        return CacheEntry(
            cache_id=cache_id,
            scope=self.scope,
            question=question,
            answer=answer,
            embedding=vector,
            embedding_model=self.settings.embedding_model_id,
            embedding_dimensions=self.settings.embedding_dimensions,
            created_at=now,
            expires_at=now + timedelta(seconds=self.settings.cache_ttl_seconds),
            origin_region=self.settings.aws_region,
        )

    # If saving fails, the user must still get the answer. So log it and carry on.

    def _save_to_valkey(self, entry: CacheEntry) -> None:
        try:
            self.store.save(entry)
        except ValkeyError:
            logger.exception("Could not save answer %s in Valkey", entry.cache_id)

    def _save_permanently(self, response: ChatResponse, result: Result) -> None:
        if result.new_entry:
            self._save_to_dynamodb(result.new_entry)
        self._record(response, result)

    def _save_to_dynamodb(self, entry: CacheEntry) -> None:
        try:
            self.repository.save(entry)
        except BotoCoreError, ClientError:
            logger.exception("Could not save answer %s in DynamoDB", entry.cache_id)

    def _release(self, name: str, token: str) -> None:
        try:
            self.locks.release(name, token)
        except ValkeyError:
            # The lock ends by itself after LOCK_SECONDS.
            logger.exception("Could not release the lock for %s", name)

    def _record(self, response: ChatResponse, result: Result) -> None:
        """Save the numbers for the totals on the web page."""
        metric = RequestMetric(
            request_id=response.request_id,
            cache_status=response.cache_status,
            cache_id=result.cache_id,
            similarity_score=response.similarity_score,
            response_time_ms=response.response_time_ms,
            embedding_cost=result.embedding_cost,
            inference_cost=result.inference_cost,
            baseline_cost=result.baseline_cost,
            net_cost_saved=response.net_cost_saved,
            region=response.region,
            timestamp=datetime.now(UTC),
        )
        try:
            self.recorder.record(metric)
        except BotoCoreError, ClientError:
            logger.exception("Could not save the metric for %s", response.request_id)
