output "app_id" {
  description = "frontend/deploy.sh needs this"
  value       = aws_amplify_app.this.id
}

output "page_url" {
  description = "Add this to allowed_origins in both regions"
  value       = "https://${aws_amplify_branch.main.branch_name}.${aws_amplify_app.this.default_domain}"
}
