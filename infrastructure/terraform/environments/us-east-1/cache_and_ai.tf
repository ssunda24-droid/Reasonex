# Member 1: the Valkey server and the permission to use our AI models.

module "elasticache" {
  source = "../../modules/elasticache"

  name_prefix       = var.name_prefix
  subnet_ids        = module.networking.private_subnet_ids
  security_group_id = module.networking.valkey_security_group_id
}

module "bedrock_iam" {
  source = "../../modules/bedrock-iam"

  name_prefix = var.name_prefix
  aws_region  = var.aws_region
}

output "valkey_host" {
  value = module.elasticache.valkey_host
}

output "bedrock_policy_arn" {
  value = module.bedrock_iam.app_policy_arn
}