variable "name_prefix" {
  description = "Prefix for resource names"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID for the target group"
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnets for the ALB"
  type        = list(string)
}

variable "security_group_id" {
  description = "ALB security group ID"
  type        = string
}

variable "certificate_arn" {
  description = "Regional ACM certificate ARN"
  type        = string
}

variable "app_port" {
  description = "Backend container port"
  type        = number
  default     = 8000
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}