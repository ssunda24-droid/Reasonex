module "ecr" {
  source = "../../modules/ecr"

  repository_name               = "reasonex-backend"
  mutable_tag_filters           = ["dev"]
  untagged_image_retention_days = 7
}

resource "aws_ecr_registry_scanning_configuration" "this" {
  scan_type = "BASIC"

  rule {
    scan_frequency = "SCAN_ON_PUSH"

    repository_filter {
      filter      = module.ecr.repository_name
      filter_type = "WILDCARD"
    }
  }
}