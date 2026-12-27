variable "name_prefix" {
  description = "Prefix used for resource names"
  type        = string
}

variable "subnet_ids" {
  description = "Private subnets, so the internet cannot reach Valkey"
  type        = list(string)
}

variable "security_group_id" {
  description = "Security group that only lets our app in"
  type        = string
}

variable "node_type" {
  description = "Server size. Bigger sizes cost more"
  type        = string
  default     = "cache.t4g.small"
}