variable "name_prefix" {
  description = "Prefix for resource names"
  type        = string
}

variable "retention_in_days" {
  description = "Number of days to retain logs"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}