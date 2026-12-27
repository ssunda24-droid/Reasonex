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

variable "certificate_arn" {
  description = "Regional ACM certificate ARN for HTTPS"
  type        = string
}

# ECS deployment

variable "image_tag" {
  description = "Backend Docker image tag"
  type        = string
  default     = "dev"
}

variable "desired_count" {
  description = "Number of running ECS tasks"
  type        = number
  default     = 2

  validation {
    condition     = contains([0, 1, 2], var.desired_count)
    error_message = "Desired count must be 0, 1 or 2."
  }
}

# Bedrock

variable "text_model_id" {
  description = "Bedrock text generation model ID"
  type        = string
  default     = "us.amazon.nova-2-lite-v1:0"
}

variable "bedrock_policy_arn" {
  description = "IAM policy ARN for Bedrock access"
  type        = string
}

# DynamoDB

variable "dynamodb_table_name" {
  description = "DynamoDB global table name"
  type        = string
  default     = "reasonex"
}

variable "dynamodb_policy_arn" {
  description = "IAM policy ARN for DynamoDB access"
  type        = string
}

# ElastiCache

variable "valkey_host" {
  description = "Regional Valkey endpoint hostname"
  type        = string
}

# Secrets

variable "admin_key_parameter_arn" {
  description = "SSM SecureString parameter ARN for ADMIN_KEY"
  type        = string
}

# Frontend

variable "allowed_origins" {
  description = "Allowed frontend origins for CORS"
  type        = list(string)
  default     = ["http://localhost:5173"]
}