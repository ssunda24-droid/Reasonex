"""Runs against DynamoDB Local. Start it with: docker compose up -d dynamodb"""

import socket
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_contracts import make_entry
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.cache.client import connect
from app.contracts.schemas import CacheStatus, RequestMetric
from app.core.config import get_settings
from app.main import app
from app.persistence.dynamodb import create_client, create_local_table
from app.persistence.repository import (
    DynamoCacheRepository,
    DynamoFailureSwitch,
    DynamoMetricsReader,
    DynamoMetricsRecorder,
)


@pytest.fixture(scope="module")
def client():
    try:
        socket.create_connection(("localhost", 8001), timeout=1).close()
    except OSError:
        pytest.skip("DynamoDB Local is off. Run: docker compose up -d dynamodb")
    return create_client("us-east-1", "http://localhost:8001")


@pytest.fixture
def table(client):
    """A new empty table for each test, so tests cannot affect each other."""
    name = f"test-{uuid4()}"
    create_local_table(client, name)
    yield name
    client.delete_table(TableName=name)


def test_saved_entry_comes_back_unchanged(client, table):
    entry = make_entry(
        embedding=[i / 7 for i in range(1024)], embedding_dimensions=1024
    )
    repository = DynamoCacheRepository(client, table)
    repository.save(entry)
    assert list(repository.list_entries()) == [entry]


def test_saving_twice_keeps_one_copy_with_the_newest_answer(client, table):
    repository = DynamoCacheRepository(client, table)
    repository.save(make_entry(answer="Old"))
    repository.save(make_entry(answer="New"))
    assert [entry.answer for entry in repository.list_entries()] == ["New"]


def test_list_reads_past_the_one_megabyte_page_limit(client, table):
    repository = DynamoCacheRepository(client, table)
    for number in range(5):
        repository.save(make_entry(cache_id=str(number), answer="x" * 300_000))
    assert len(list(repository.list_entries())) == 5


def test_expiry_is_saved_as_whole_seconds_for_dynamodb(client, table):
    entry = make_entry()
    DynamoCacheRepository(client, table).save(entry)
    item = client.get_item(
        TableName=table, Key={"pk": {"S": "CACHE"}, "sk": {"S": entry.cache_id}}
    )["Item"]
    assert item["expires_at"] == {"N": str(int(entry.expires_at.timestamp()))}


def test_damaged_entry_is_logged_and_the_rest_are_returned(client, table, caplog):
    repository = DynamoCacheRepository(client, table)
    good = make_entry(cache_id="good")
    repository.save(good)
    client.put_item(
        TableName=table,
        Item={
            "pk": {"S": "CACHE"},
            "sk": {"S": "damaged"},
            "data": {"S": '{"answer": "secret"}'},
        },
    )
    client.put_item(TableName=table, Item={"pk": {"S": "CACHE"}, "sk": {"S": "empty"}})
    assert list(repository.list_entries()) == [good]
    assert "damaged" in caplog.text
    assert "empty" in caplog.text
    assert "secret" not in caplog.text


def make_metric(**changes) -> RequestMetric:
    values = {
        "request_id": "req-1",
        "cache_status": CacheStatus.MISS,
        "response_time_ms": 900.5,
        "embedding_cost": 0.00001,
        "inference_cost": 0.0004,
        "baseline_cost": 0.0004,
        "net_cost_saved": -0.00001,
        "region": "us-east-1",
        "timestamp": datetime.now(UTC),
    }
    return RequestMetric(**(values | changes))


def test_metric_is_stored_once_and_kept_apart_from_answers(client, table):
    metric = make_metric()
    recorder = DynamoMetricsRecorder(client, table)
    recorder.record(metric)
    recorder.record(metric)

    items = client.scan(TableName=table)["Items"]
    assert len(items) == 1
    assert RequestMetric.model_validate_json(items[0]["data"]["S"]) == metric
    assert list(DynamoCacheRepository(client, table).list_entries()) == []


def test_totals_add_up_both_regions_and_count_each_request_once(client, table):
    recorder = DynamoMetricsRecorder(client, table)
    for request_id, status, time_ms, saved, region in [
        ("1", CacheStatus.MISS, 900, -0.001, "us-east-1"),
        ("2", CacheStatus.EXACT_HIT, 10, 0.004, "us-east-1"),
        ("2", CacheStatus.EXACT_HIT, 10, 0.004, "us-east-1"),  # saved twice
        ("3", CacheStatus.SEMANTIC_HIT, 90, 0.003, "us-west-2"),
        ("4", CacheStatus.SEMANTIC_HIT, 100, 0.003, "us-west-2"),
        ("5", CacheStatus.BYPASS, 400, 0, "us-west-2"),
    ]:
        recorder.record(
            make_metric(
                request_id=request_id,
                cache_status=status,
                response_time_ms=time_ms,
                net_cost_saved=saved,
                region=region,
            )
        )
    DynamoCacheRepository(client, table).save(make_entry())  # must not be counted

    totals = DynamoMetricsReader(client, table, {}).totals()
    assert totals.total_requests == 5
    assert (totals.exact_hits, totals.semantic_hits) == (1, 2)
    assert (totals.misses, totals.bypasses) == (1, 1)
    assert totals.average_response_time_ms == 300
    assert totals.net_cost_saved == pytest.approx(0.009)


def test_totals_are_zero_before_the_first_request(client, table):
    totals = DynamoMetricsReader(client, table, {"rag": "What is RAG?"}).totals()
    assert (totals.total_requests, totals.average_response_time_ms) == (0, 0)
    assert totals.popular_questions == []


def test_popular_questions_are_approved_ones_with_the_most_asked_first(client, table):
    recorder = DynamoMetricsRecorder(client, table)
    asked = ["dns", "rag", "rag", "private", "private", "private", None, "tcp", "tcp"]
    asked += ["rag", "git"]
    for number, cache_id in enumerate(asked):
        recorder.record(make_metric(request_id=str(number), cache_id=cache_id))

    approved = {"rag": "What is RAG?", "dns": "What is DNS?", "tcp": "What is TCP?"}
    approved |= {"git": "What is Git?", "api": "What is an API?"}  # api: never asked
    popular = DynamoMetricsReader(client, table, approved).totals().popular_questions
    assert [(item.question, item.times_asked) for item in popular] == [
        ("What is RAG?", 3),
        ("What is TCP?", 2),
        ("What is DNS?", 1),
    ]


def test_failure_switch_affects_only_its_own_region(client, table):
    virginia = DynamoFailureSwitch(client, table, "us-east-1")
    virginia_second_copy = DynamoFailureSwitch(client, table, "us-east-1")
    oregon = DynamoFailureSwitch(client, table, "us-west-2")
    assert not virginia.is_enabled()  # off until someone turns it on

    state = virginia.set_enabled(True)
    assert (state.region, state.enabled) == ("us-east-1", True)
    assert virginia_second_copy.is_enabled()
    assert not oregon.is_enabled()

    virginia.set_enabled(False)
    assert not virginia_second_copy.is_enabled()


@pytest.fixture
def settings(table, monkeypatch):
    """Settings for the real app, using this test's own table."""
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    monkeypatch.setenv("TEXT_MODEL_ID", "model-1")
    monkeypatch.setenv("ADMIN_KEY", "test-key")
    monkeypatch.setenv("VALKEY_HOST", "localhost")
    monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", "http://localhost:8001")
    monkeypatch.setenv("DYNAMODB_TABLE_NAME", table)
    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()


def test_real_app_restores_a_saved_answer(client, table, settings):
    """Also needs Valkey. Checks that app/main.py connects everything correctly."""
    valkey = connect(settings)
    try:
        valkey.ping()
    except ValkeyConnectionError:
        pytest.skip("Valkey is off. Run: docker compose up -d --wait")
    entry = make_entry(
        cache_id=f"test-{uuid4()}",
        embedding=[0.1] * settings.embedding_dimensions,
        embedding_dimensions=settings.embedding_dimensions,
        embedding_model=settings.embedding_model_id,
    )
    DynamoCacheRepository(client, table).save(entry)

    with TestClient(app) as api:  # "with" runs the real startup code
        response = api.post("/v1/cache/rebuild", headers={"X-Admin-Key": "test-key"})

    assert response.status_code == 200
    assert (response.json()["region"], response.json()["restored"]) == ("us-west-2", 1)
    assert valkey.delete(f"answer:{entry.cache_id}") == 1  # it really was in Valkey
