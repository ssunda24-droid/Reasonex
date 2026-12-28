module "certificate" {
  source = "../../modules/certificate"

  zone_name   = "barath.fyi"
  domain_name = "*.reasonex.barath.fyi"
}
