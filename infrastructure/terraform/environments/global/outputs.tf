output "dynamodb_table_name" {
  value = module.dynamodb.table_name
}

output "dynamodb_app_policy_arn" {
  value = module.dynamodb.app_policy_arn
}
