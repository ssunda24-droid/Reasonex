output "ecr_repository_url" {
  description = "Regional ECR repository URL"
  value       = module.ecr.repository_url
}

output "ecr_repository_arn" {
  description = "Regional ECR repository ARN"
  value       = module.ecr.repository_arn
}

output "ecr_repository_name" {
  description = "Regional ECR repository name"
  value       = module.ecr.repository_name
}