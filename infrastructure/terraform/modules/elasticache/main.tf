# The Valkey server that keeps our saved answers.

# Tells AWS which part of our network Valkey can live in.
resource "aws_elasticache_subnet_group" "this" {
  name       = "${var.name_prefix}-valkey"
  subnet_ids = var.subnet_ids
}

# AWS asks for at least 30% spare memory to use vector search on this small
# server. The normal setting is only 25%.
resource "aws_elasticache_parameter_group" "this" {
  name   = "${var.name_prefix}-valkey9"
  family = "valkey9"

  parameter {
    name  = "reserved-memory-percent"
    value = "30"
  }
}

resource "aws_elasticache_replication_group" "this" {
  replication_group_id = "${var.name_prefix}-valkey"
  description          = "Saved answers for Reasonex"

  # Vector search needs Valkey 8.2 or newer. Our laptops also use 9.2.
  engine               = "valkey"
  engine_version       = "9.2"
  parameter_group_name = aws_elasticache_parameter_group.this.name
  node_type            = var.node_type

  # One server only, to save money. If it fails, the app calls the AI instead,
  # and we can reload the answers from DynamoDB.
  num_cache_clusters         = 1
  automatic_failover_enabled = false

  subnet_group_name  = aws_elasticache_subnet_group.this.name
  security_group_ids = [var.security_group_id]

  # Encrypt data while it travels and while it is stored.
  # The app needs VALKEY_TLS=true to connect.
  transit_encryption_enabled = true
  at_rest_encryption_enabled = true

  # No backups, because DynamoDB already keeps a safe copy.
  snapshot_retention_limit = 0

  # Make changes now instead of waiting for the weekly maintenance time.
  apply_immediately = true
}