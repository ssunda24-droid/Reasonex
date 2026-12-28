# Looked up only. The domain was bought by hand, so Terraform never creates or deletes its zone.
data "aws_route53_zone" "this" {
  name = var.zone_name
}

resource "aws_acm_certificate" "this" {
  domain_name       = var.domain_name
  validation_method = "DNS"

  # The load balancer must get the new certificate before the old one is removed.
  lifecycle {
    create_before_destroy = true
  }
}

# This record proves to AWS that we own the domain.
resource "aws_route53_record" "validation" {
  for_each = {
    for option in aws_acm_certificate.this.domain_validation_options : option.domain_name => option
  }

  zone_id = data.aws_route53_zone.this.zone_id
  name    = each.value.resource_record_name
  type    = each.value.resource_record_type
  records = [each.value.resource_record_value]
  ttl     = 60

  # Both regions need the same record, so the second one must be allowed to write it again.
  # shortcut: destroying one region deletes it for both, apply the other region again to restore it.
  allow_overwrite = true
}

# Waits until AWS has issued the certificate.
resource "aws_acm_certificate_validation" "this" {
  certificate_arn         = aws_acm_certificate.this.arn
  validation_record_fqdns = [for record in aws_route53_record.validation : record.fqdn]
}
