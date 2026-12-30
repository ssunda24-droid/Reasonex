
data "aws_route53_zone" "main" {
  name         = var.zone_name
  private_zone = false
}

resource "aws_route53_health_check" "regional" {
  fqdn              = var.regional_hostname
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health"
  failure_threshold = 3
  request_interval  = 30
  enable_sni        = true

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-health"
  })
}

resource "aws_route53_record" "api" {
  zone_id = data.aws_route53_zone.main.zone_id
  name    = var.api_domain_name
  type    = "A"

  set_identifier  = "reasonex-${lower(var.failover_role)}"
  health_check_id = aws_route53_health_check.regional.id

  failover_routing_policy {
    type = var.failover_role
  }

  alias {
    name                   = var.alb_dns_name
    zone_id                = var.alb_zone_id
    evaluate_target_health = true
  }
}
