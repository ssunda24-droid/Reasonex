# Things both regions share. They are created once, with their own Terraform state.

module "dynamodb" {
  source = "../../modules/dynamodb"

  table_name     = var.table_name
  replica_region = var.replica_region
}

module "amplify" {
  source = "../../modules/amplify"

  name = "reasonex"
}
