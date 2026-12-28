variable "table_name" {
  description = "Name of the table. The app reads it from DYNAMODB_TABLE_NAME"
  type        = string
}

variable "replica_region" {
  description = "Backup region that gets a copy of the table"
  type        = string
}
