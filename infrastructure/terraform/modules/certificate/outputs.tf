output "certificate_arn" {
  description = "Issued certificate, ready for the HTTPS listener"
  value       = aws_acm_certificate_validation.this.certificate_arn
}
