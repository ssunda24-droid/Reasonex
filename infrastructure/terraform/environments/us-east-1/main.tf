# actual call to out network module is here.

# data - read information from existing AWS infrastructure
data "aws_availability_zones" "available" {
  state = "available"

  filter {
    name   = "zone-type"
    values = ["availability-zone"]
  }
}

# module - instantiate a reusable terraform configuration.

module "networking" {
  source = "../../modules/networking"

  name_prefix = var.name_prefix
  vpc_cidr    = var.vpc_cidr

  availability_zones = slice(
    sort(data.aws_availability_zones.available.names),
    0,
    2
  )

  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  app_port             = var.app_port
}