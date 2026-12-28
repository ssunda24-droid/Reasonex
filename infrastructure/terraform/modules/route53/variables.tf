
variable "zone_name" {
  description = "Existing public Route 53 hosted zone"
  type        = string
}

variable "api_domain_name" {
  description = "Shared API hostname for regional failover"
  type        = string
}

variable "regional_hostname" {
  description = "Regional endpoint monitored by Route 53"
  type        = string
}

variable "alb_dns_name" {
  description = "Regional ALB DNS name"
  type        = string
}

variable "alb_zone_id" {
  description = "Regional ALB hosted zone ID"
  type        = string
}

variable "failover_role" {
  description = "Primary or secondary failover role"
  type        = string

  validation {
    condition     = contains(["PRIMARY", "SECONDARY"], var.failover_role)
    error_message = "Failover role must be PRIMARY or SECONDARY."
  }
}

variable "name_prefix" {
  description = "Regional resource name prefix"
  type        = string
}

variable "tags" {
  description = "Tags for Route 53 health checks"
  type        = map(string)
  default     = {}
}
