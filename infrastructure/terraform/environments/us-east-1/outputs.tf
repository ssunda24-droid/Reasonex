# expose networking outputs from regional environements

output "vpc_id" {
  value = module.networking.vpc_id
}

output "public_subnet_ids" {
  value = module.networking.public_subnet_ids
}

output "private_subnet_ids" {
  value = module.networking.private_subnet_ids
}

output "alb_security_group_id" {
  value = module.networking.alb_security_group_id
}

output "ecs_security_group_id" {
  value = module.networking.ecs_security_group_id
}

output "valkey_security_group_id" {
  value = module.networking.valkey_security_group_id
}

output "availability_zones" {
  value = module.networking.availability_zones
}