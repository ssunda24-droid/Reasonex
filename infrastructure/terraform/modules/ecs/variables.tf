variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "repository_url" {
  type = string
}

variable "image_tag" {
  type    = string
  default = "dev"
}

variable "cpu_architecture" {
  type    = string
  default = "ARM64"
}

variable "task_cpu" {
  type    = number
  default = 512
}

variable "task_memory" {
  type    = number
  default = 1024
}

variable "desired_count" {
  type    = number
  default = 1

  validation {
    condition     = contains([0, 1, 2], var.desired_count)
    error_message = "Desired count must be 0, 1 or 2."
  }
}

variable "container_port" {
  type    = number
  default = 8000
}

variable "subnet_ids" {
  type = list(string)
}

variable "security_group_id" {
  type = string
}

variable "target_group_arn" {
  type = string
}

variable "log_group_name" {
  type = string
}

variable "app_policy_arns" {
  description = "Application IAM policies keyed by purpose"
  type        = map(string)
  default     = {}
}

variable "environment_variables" {
  description = "Non-sensitive container environment variables"
  type        = map(string)
  default     = {}
}

variable "secret_arns" {
  description = "Container secret names mapped to SSM parameter ARNs"
  type        = map(string)
  default     = {}
}

variable "tags" {
  type    = map(string)
  default = {}
}