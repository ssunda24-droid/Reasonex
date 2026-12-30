module "route53" {
  source = "../../modules/route53"

  zone_name         = "barath.fyi"
  api_domain_name   = "api.reasonex.barath.fyi"
  regional_hostname = aws_route53_record.virginia.fqdn
  alb_dns_name      = module.alb.alb_dns_name
  alb_zone_id       = module.alb.alb_zone_id
  failover_role     = "PRIMARY"
  name_prefix       = var.name_prefix
}

output "api_url" {
  value = module.route53.api_url
}

output "health_check_id" {
  value = module.route53.health_check_id
}