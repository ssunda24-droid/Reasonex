module "cloudwatch" {
  source = "../../modules/cloudwatch"

  name_prefix       = var.name_prefix
  retention_in_days = 7
}

output "backend_log_group_name" {
  value = module.cloudwatch.log_group_name
}