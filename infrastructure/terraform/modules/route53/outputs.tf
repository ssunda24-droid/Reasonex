
output "api_url" {
  description = "Shared HTTPS API address"
  value       = "https://${aws_route53_record.api.name}"
}

output "health_check_id" {
  description = "Regional Route 53 health check ID"
  value       = aws_route53_health_check.regional.id
}
