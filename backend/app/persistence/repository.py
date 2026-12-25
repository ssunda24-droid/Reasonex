"""Saves answers, request metrics and the failure switch in DynamoDB.

| Item           | pk     | sk         |
| -------------- | ------ | ---------- |
| Saved answer   | CACHE  | cache_id   |
| Request metric | METRIC | request_id |
| Failure switch | SWITCH | region     |
"""

import logging
from collections.abc import Iterator

from botocore.client import BaseClient
from pydantic import ValidationError

from app.contracts.schemas import CacheEntry, FailureSwitchState, RequestMetric

logger = logging.getLogger(__name__)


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
        # DynamoDB returns at most 1 MB at a time, so read page after page.
        pages = self._client.get_paginator("query").paginate(
            TableName=self._table_name,
            KeyConditionExpression="pk = :pk",
            ExpressionAttributeValues={":pk": {"S": "CACHE"}},
        )
        for page in pages:
            for item in page["Items"]:
                try:
                    yield CacheEntry.model_validate_json(item["data"]["S"])
                except ValidationError as error:
                    # One damaged item must not stop the others being restored.
                    # Log only the problem, not the saved question and answer.
                    logger.error(
                        "Skipped unreadable cache entry %s: %s",
                        item["sk"]["S"],
                        error.errors(include_input=False, include_url=False),
                    )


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
