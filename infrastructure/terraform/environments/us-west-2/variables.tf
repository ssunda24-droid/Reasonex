variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "us-west-2"
}

variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
  default     = "reasonex-usw2"
}

variable "vpc_cidr" {
  description = "Regional VPC CIDR"
  type        = string
  default     = "10.1.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Public subnet CIDRs"
  type        = list(string)

  default = [
    "10.1.1.0/24",
    "10.1.2.0/24"
  ]
}

variable "private_subnet_cidrs" {
  description = "Private subnet CIDRs"
  type        = list(string)

  default = [
    "10.1.3.0/24",
    "10.1.4.0/24"
  ]
}

variable "app_port" {
  description = "Backend application port"
  type        = number
  default     = 8000
}