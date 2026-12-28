variable "aws_region" {
  description = "Main region, where the table is created"
  type        = string
  default     = "us-east-1"
}

variable "table_name" {
  description = "Name of the DynamoDB table"
  type        = string
  default     = "reasonex"
}

variable "replica_region" {
  description = "Backup region, which gets a copy of the table"
  type        = string
  default     = "us-west-2"
}
