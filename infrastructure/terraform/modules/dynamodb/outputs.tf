output "table_name" {
  description = "Set this as DYNAMODB_TABLE_NAME on the ECS tasks"
  value       = aws_dynamodb_table.this.name
}

output "app_policy_arn" {
  description = "Attach this policy to the ECS task role"
  value       = aws_iam_policy.app.arn
}
