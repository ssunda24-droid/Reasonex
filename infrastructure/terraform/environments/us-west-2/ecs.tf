data "aws_caller_identity" "current" {}

# The page address comes from the global setup, so apply that one first.
data "terraform_remote_state" "global" {
  backend = "s3"

  config = {
    bucket = "reasonex-terraform-state-${data.aws_caller_identity.current.account_id}"
    key    = "global/terraform.tfstate"
    region = "us-east-1"
  }
}

data "aws_iam_policy" "dynamodb" {
  name = "reasonex-app-dynamodb"
}

module "ecs" {
  source = "../../modules/ecs"

  name_prefix      = var.name_prefix
  aws_region       = var.aws_region
  repository_url   = module.ecr.repository_url
  image_tag        = module.ecr.image_tag
  cpu_architecture = "ARM64"

  task_cpu       = 512
  task_memory    = 1024
  desired_count  = var.desired_count
  container_port = var.app_port

  subnet_ids        = module.networking.public_subnet_ids
  security_group_id = module.networking.ecs_security_group_id
  target_group_arn  = module.alb.target_group_arn
  log_group_name    = module.cloudwatch.log_group_name

  app_policy_arns = {
    bedrock  = module.bedrock_iam.app_policy_arn
    dynamodb = data.aws_iam_policy.dynamodb.arn
  }

  environment_variables = {
    AWS_REGION           = var.aws_region
    TEXT_MODEL_ID        = var.text_model_id
    EMBEDDING_MODEL_ID   = "amazon.titan-embed-text-v2:0"
    EMBEDDING_DIMENSIONS = "1024"
    VALKEY_HOST          = module.elasticache.valkey_host
    VALKEY_PORT          = "6379"
    VALKEY_TLS           = "true"
    DYNAMODB_TABLE_NAME  = var.dynamodb_table_name
    ALLOWED_ORIGINS      = jsonencode(compact(concat(var.allowed_origins, [try(data.terraform_remote_state.global.outputs.page_url, "")])))
  }

  secret_arns = {
    # Only the address. Reading the key here would save it in the Terraform state.
    ADMIN_KEY = "arn:aws:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter/reasonex/admin-key"
  }

  depends_on = [module.alb]
}

output "ecs_cluster_name" {
  value = module.ecs.cluster_name
}

output "ecs_service_name" {
  value = module.ecs.service_name
}

output "ecs_task_definition_arn" {
  value = module.ecs.task_definition_arn
}

output "ecs_task_role_arn" {
  value = module.ecs.task_role_arn
}

output "ecs_execution_role_arn" {
  value = module.ecs.execution_role_arn
}