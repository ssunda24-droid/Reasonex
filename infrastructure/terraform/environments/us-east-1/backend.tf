
terraform {
  backend "s3" {
    bucket       = "reasonex-terraform-state-948809293893"
    key          = "us-east-1/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
