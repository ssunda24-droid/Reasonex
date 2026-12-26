# for other terraform modules to use the resources we created here
output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.this.id
}

output "public_subnet_ids" {
  description = "IDs of public subnets"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of private subnets"
  value       = aws_subnet.private[*].id
}

output "alb_security_group_id" {
  description = "Security group ID for ALB"
  value       = aws_security_group.alb.id
}

output "ecs_security_group_id" {
  description = "Security group ID for ECS"
  value       = aws_security_group.ecs.id
}

output "valkey_security_group_id" {
  description = "Security group ID for ElastiCache"
  value       = aws_security_group.valkey.id
}

output "availability_zones" {
  description = "Availability zones used by the VPC"
  value       = var.availability_zones
}