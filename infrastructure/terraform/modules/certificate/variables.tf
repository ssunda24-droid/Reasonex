variable "zone_name" {
  description = "Route 53 zone that holds the domain"
  type        = string
}

variable "domain_name" {
  description = "Name the certificate covers"
  type        = string
}
