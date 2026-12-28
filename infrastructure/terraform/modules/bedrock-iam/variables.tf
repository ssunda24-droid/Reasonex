variable "name_prefix" {
  description = "Prefix used for resource names"
  type        = string
}

variable "aws_region" {
  description = "Region where the app runs"
  type        = string
}

variable "text_model" {
  description = "AI model that writes answers, without the us. at the start"
  type        = string
  default     = "amazon.nova-2-lite-v1:0"
}

variable "text_model_regions" {
  description = "Regions where AWS may run the text model for us"
  type        = list(string)
  default     = ["us-east-1", "us-east-2", "us-west-2"]
}

variable "embedding_model" {
  description = "AI model that turns questions into numbers"
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}