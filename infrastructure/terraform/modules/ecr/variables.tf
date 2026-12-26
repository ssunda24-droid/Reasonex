variable "repository_name" {
  description = "Name of the ECR repository"
  type        = string
}

variable "mutable_tag_filters" {
  description = "Image tags that can be overwritten"
  type        = list(string)
  default     = ["dev"]
}

variable "untagged_image_retention_days" {
  description = "Number of days to retain untagged images"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}