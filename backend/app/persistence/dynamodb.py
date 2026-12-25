"""Connects to DynamoDB and describes our one table.

Every item has two keys: pk says what kind of item it is, sk says which one.
"""

import boto3
from botocore.client import BaseClient
from botocore.config import Config

from app.core.config import get_settings


def create_client(region: str, endpoint_url: str | None = None) -> BaseClient:
    """Connect to DynamoDB in this region, or to a local copy at endpoint_url."""
    # The local copy accepts any keys, so never send it real ones.
    local_keys = (
        {"aws_access_key_id": "local", "aws_secret_access_key": "local"}
        if endpoint_url
        else {}
    )
    return boto3.client(
        "dynamodb",
        region_name=region,
        endpoint_url=endpoint_url,
        config=Config(
            connect_timeout=2,
            read_timeout=2,
            # 3 attempts = the first try plus two retries, with growing waits.
            retries={"total_max_attempts": 3, "mode": "standard"},
        ),
        **local_keys,
    )


def create_local_table(client: BaseClient, table_name: str) -> None:
    """Create the table for laptops and tests. On AWS, Terraform creates it."""
    client.create_table(
        TableName=table_name,
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
            {"AttributeName": "sk", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "sk", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    client.get_waiter("table_exists").wait(TableName=table_name)


# Creates the laptop table: uv run python -m app.persistence.dynamodb
if __name__ == "__main__":
    settings = get_settings()
    if not settings.dynamodb_endpoint_url:
        raise SystemExit("Set DYNAMODB_ENDPOINT_URL. This is only for laptops.")
    client = create_client(settings.aws_region, settings.dynamodb_endpoint_url)
    try:
        create_local_table(client, settings.dynamodb_table_name)
    except client.exceptions.ResourceInUseException:
        print("The table already exists, so there is nothing to do.")
