data "aws_route53_zone" "main" {
  name = "barath.fyi"
}

# Always reaches Virginia. The shared failover address is a separate record.
resource "aws_route53_record" "virginia" {
  zone_id = data.aws_route53_zone.main.zone_id
  name    = "use1.reasonex.barath.fyi"
  type    = "A"

  alias {
    name                   = module.alb.alb_dns_name
    zone_id                = module.alb.alb_zone_id
    evaluate_target_health = false
  }
}

output "virginia_url" {
  value = "https://${aws_route53_record.virginia.name}"
}
