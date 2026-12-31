# Hosts the web page. It is not connected to GitHub, because Terraform would need a
# GitHub token and would save it in the state file. frontend/deploy.sh uploads the page.

resource "aws_amplify_app" "this" {
  name     = var.name
  platform = "WEB" # only static files, no server
}

resource "aws_amplify_branch" "main" {
  app_id      = aws_amplify_app.this.id
  branch_name = "main"
  stage       = "PRODUCTION"
}

# Our own address. The Amplify address changes when the app is created again, this one does not.
resource "aws_amplify_domain_association" "this" {
  app_id      = aws_amplify_app.this.id
  domain_name = var.domain_name

  sub_domain {
    branch_name = aws_amplify_branch.main.branch_name
    prefix      = ""
  }

  # Amplify can only verify the domain after the records below exist. Waiting here would never end.
  wait_for_verification = false
}

# Looked up only, like in the certificate module.
data "aws_route53_zone" "this" {
  name = var.zone_name
}

locals {
  # Amplify returns each record as one text: "<name> CNAME <target>". The page record has no name.
  certificate_record = split(" ", aws_amplify_domain_association.this.certificate_verification_dns_record)
  page_record        = split(" ", one(aws_amplify_domain_association.this.sub_domain).dns_record)
}

# Proves to AWS that we own the domain, so Amplify gets its HTTPS certificate.
resource "aws_route53_record" "certificate" {
  zone_id = data.aws_route53_zone.this.zone_id
  name    = local.certificate_record[0]
  type    = "CNAME"
  records = [local.certificate_record[2]]
  ttl     = 300

  # Amplify may have created the same record already, because the domain is in our account.
  allow_overwrite = true
}

# Sends visitors to the page. Amplify creates the same record by itself. It is here too, so
# destroy always removes it. The type must match Amplify's, or AWS refuses it.
resource "aws_route53_record" "page" {
  zone_id = data.aws_route53_zone.this.zone_id
  name    = var.domain_name
  type    = "A"

  alias {
    name                   = local.page_record[2]
    zone_id                = "Z2FDTNDATAQYW2" # the same for every CloudFront address
    evaluate_target_health = false
  }

  allow_overwrite = true
}
