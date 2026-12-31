"""Saves answers, request metrics and the failure switch in DynamoDB.

| Item           | pk     | sk         |
| -------------- | ------ | ---------- |
| Saved answer   | CACHE  | cache_id   |
| Request metric | METRIC | request_id |
| Failure switch | SWITCH | region     |
"""

import logging
from collections import Counter
from collections.abc import Iterator

from botocore.client import BaseClient
from pydantic import ValidationError

from app.contracts.schemas import (
    CacheEntry,
    CacheStatus,
    FailureSwitchState,
    MetricsTotals,
    PopularQuestion,
    RequestMetric,
)

logger = logging.getLogger(__name__)
POPULAR_QUESTIONS_SHOWN = 3


def _list_items[Item: (CacheEntry, RequestMetric)](
    client: BaseClient, table_name: str, pk: str, item_type: type[Item]
) -> Iterator[Item]:
    """Yield every saved item of one kind."""
    # DynamoDB returns at most 1 MB at a time, so read page after page.
    pages = client.get_paginator("query").paginate(
        TableName=table_name,
        KeyConditionExpression="pk = :pk",
        ExpressionAttributeValues={":pk": {"S": pk}},
    )
    for page in pages:
        for item in page["Items"]:
            try:
                # No data at all is read as empty text, which is also unreadable.
                data = item.get("data", {}).get("S", "")
                yield item_type.model_validate_json(data)
            except ValidationError as error:
                # One damaged item must not stop the others being read.
                # Log only the problem, not the saved question and answer.
                logger.error(
                    "Skipped unreadable %s item %s: %s",
                    pk,
                    item["sk"]["S"],
                    error.errors(include_input=False, include_url=False),
                )


class DynamoCacheRepository:
    """Implements CacheRepository."""

    def __init__(self, client: BaseClient, table_name: str) -> None:
        self._client = client
        self._table_name = table_name

    def save(self, entry: CacheEntry) -> None:
        # The same cache_id gives the same key, so saving again replaces the item.
        self._client.put_item(
            TableName=self._table_name,
            Item={
                "pk": {"S": "CACHE"},
                "sk": {"S": entry.cache_id},
                # JSON text keeps every embedding number exactly as it was.
                "data": {"S": entry.model_dump_json()},
                # DynamoDB deletes the item some time after this (in seconds).
                "expires_at": {"N": str(int(entry.expires_at.timestamp()))},
            },
        )

    def list_entries(self) -> Iterator[CacheEntry]:
        return _list_items(self._client, self._table_name, "CACHE", CacheEntry)


class DynamoMetricsRecorder:
    """Implements MetricsRecorder."""

    def __init__(self, client: BaseClient, table_name: str) -> None:
        self._client = client
        self._table_name = table_name

    def record(self, metric: RequestMetric) -> None:
        # One item per request, not a shared counter: if both regions changed the
        # same counter, DynamoDB would keep only the last write and lose counts.
        self._client.put_item(
            TableName=self._table_name,
            Item={
                "pk": {"S": "METRIC"},
                "sk": {"S": metric.request_id},
                "data": {"S": metric.model_dump_json()},
            },
        )


class DynamoMetricsReader:
    """Implements MetricsReader."""

    def __init__(
        self, client: BaseClient, table_name: str, approved_questions: dict[str, str]
    ) -> None:
        self._client = client
        self._table_name = table_name
        self._approved_questions = approved_questions  # cache_id -> question

    def totals(self) -> MetricsTotals:
        # The table is copied to both regions, so this region's copy already holds
        # every request once. Adding the other region would count them twice.
        # shortcut: reads every request each time, fine for thousands. Save running
        # totals per region when this gets slow.
        counts: Counter[CacheStatus] = Counter()
        asked: Counter[str] = Counter()
        response_time_ms = net_cost_saved = 0.0
        for metric in _list_items(
            self._client, self._table_name, "METRIC", RequestMetric
        ):
            counts[metric.cache_status] += 1
            response_time_ms += metric.response_time_ms
            net_cost_saved += metric.net_cost_saved
            # Everyone sees this list, so never show what a visitor typed.
            if metric.cache_id in self._approved_questions:
                asked[metric.cache_id] += 1

        total = counts.total()
        return MetricsTotals(
            total_requests=total,
            exact_hits=counts[CacheStatus.EXACT_HIT],
            semantic_hits=counts[CacheStatus.SEMANTIC_HIT],
            misses=counts[CacheStatus.MISS],
            bypasses=counts[CacheStatus.BYPASS],
            average_response_time_ms=response_time_ms / total if total else 0,
            net_cost_saved=net_cost_saved,
            popular_questions=[
                PopularQuestion(
                    question=self._approved_questions[cache_id], times_asked=times
                )
                for cache_id, times in asked.most_common(POPULAR_QUESTIONS_SHOWN)
            ],
        )


class DynamoFailureSwitch:
    """Implements FailureSwitch."""

    def __init__(self, client: BaseClient, table_name: str, region: str) -> None:
        self._client = client
        self._table_name = table_name
        self._region = region
        # The table is copied to both regions, so each region has its own item.
        self._key = {"pk": {"S": "SWITCH"}, "sk": {"S": region}}

    def is_enabled(self) -> bool:
        response = self._client.get_item(
            TableName=self._table_name,
            Key=self._key,
            ConsistentRead=True,  # every app copy sees a change straight away
        )
        # No item means nobody has used the switch yet, so it is off.
        return "Item" in response and response["Item"]["enabled"]["BOOL"]

    def set_enabled(self, enabled: bool) -> FailureSwitchState:
        self._client.put_item(
            TableName=self._table_name,
            Item=self._key | {"enabled": {"BOOL": enabled}},
        )
        return FailureSwitchState(region=self._region, enabled=enabled)
