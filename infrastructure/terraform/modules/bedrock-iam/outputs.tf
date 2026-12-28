output "app_policy_arn" {
  description = "Attach this policy to the ECS task role"
  value       = aws_iam_policy.app.arn
}