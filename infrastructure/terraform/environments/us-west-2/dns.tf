data "aws_route53_zone" "main" {
  name = "barath.fyi"
}

# Always reaches Oregon. The shared failover address is a separate record.
resource "aws_route53_record" "oregon" {
  zone_id = data.aws_route53_zone.main.zone_id
  name    = "usw2.reasonex.barath.fyi"
  type    = "A"

  alias {
    name                   = module.alb.alb_dns_name
    zone_id                = module.alb.alb_zone_id
    evaluate_target_health = false
  }
}
