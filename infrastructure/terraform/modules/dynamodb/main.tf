# Our one table, and the permission to use it.

# The keys must match create_local_table in backend/app/persistence/dynamodb.py.
resource "aws_dynamodb_table" "this" {
  name         = var.table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }

  attribute {
    name = "sk"
    type = "S"
  }

  # DynamoDB deletes saved answers some time after this time has passed.
  # Metrics and the failure switch do not have it, so they stay.
  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  # DynamoDB copies every change to this region, and back again.
  # The copy only works with the stream on, which is the list of recent changes.
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  replica {
    region_name = var.replica_region
  }
}

# Only what the app does today. It never deletes items or changes the table.
data "aws_iam_policy_document" "app" {
  statement {
    actions = [
      "dynamodb:GetItem",
      "dynamodb:PutItem",
      "dynamodb:Query",
    ]
    # The table in the main region, and its copy.
    resources = concat(
      [aws_dynamodb_table.this.arn],
      [for copy in aws_dynamodb_table.this.replica : copy.arn],
    )
  }
}

# Attach this to the ECS task role, which is what the app runs as.
resource "aws_iam_policy" "app" {
  name        = "${var.table_name}-app-dynamodb"
  description = "Lets the app read and write its own DynamoDB table"
  policy      = data.aws_iam_policy_document.app.json
}
