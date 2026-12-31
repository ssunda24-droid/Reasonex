output "repository_url" {
  description = "ECR repository URL used by ECS"
  value       = aws_ecr_repository.this.repository_url
}

output "repository_arn" {
  description = "ECR repository ARN used in IAM policies"
  value       = aws_ecr_repository.this.arn
}

output "repository_name" {
  description = "Name of the ECR repository"
  value       = aws_ecr_repository.this.name
}

output "registry_id" {
  description = "ID of the ECR registry"
  value       = aws_ecr_repository.this.registry_id
}

output "image_tag" {
  description = "Tag of the image built from the current code"
  value       = local.image_tag

  # The app copies must not start before the image is uploaded.
  depends_on = [terraform_data.image]
}
