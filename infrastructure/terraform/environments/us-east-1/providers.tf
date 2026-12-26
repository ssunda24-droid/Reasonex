# configure AWS provider

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "Reasonex"
      Environment = "dev"
      ManagedBy   = "Terraform"
    }
  }
}