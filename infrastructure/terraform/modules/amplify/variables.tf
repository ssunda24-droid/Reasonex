variable "name" {
  description = "Name of the Amplify app"
  type        = string
}

variable "zone_name" {
  description = "Domain that is already in Route 53"
  type        = string
}

variable "domain_name" {
  description = "Address of the web page"
  type        = string
}
