output "dynamodb_table_name" {
  value = module.dynamodb.table_name
}

output "dynamodb_app_policy_arn" {
  value = module.dynamodb.app_policy_arn
}

output "amplify_app_id" {
  value = module.amplify.app_id
}

output "page_url" {
  value = module.amplify.page_url
}
