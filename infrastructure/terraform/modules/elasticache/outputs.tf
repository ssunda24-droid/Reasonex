output "valkey_host" {
  description = "Set this as VALKEY_HOST on the ECS tasks"
  value       = aws_elasticache_replication_group.this.primary_endpoint_address
}