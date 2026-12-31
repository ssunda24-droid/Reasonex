# Things both regions share. They are created once, with their own Terraform state.

module "dynamodb" {
  source = "../../modules/dynamodb"

  table_name     = var.table_name
  replica_region = var.replica_region
}

module "amplify" {
  source = "../../modules/amplify"

  name        = "reasonex"
  zone_name   = "barath.fyi"
  domain_name = "reasonex.barath.fyi"
}

locals {
  frontend = "${path.root}/../../../../frontend"
  page_files = [
    for file in setunion(
      fileset(local.frontend, "src/**"),
      ["index.html", "package.json", "package-lock.json", "vite.config.js", "deploy.sh"],
    ) :
    filesha256("${local.frontend}/${file}")
  ]
}

# Builds and uploads the page. Runs again when the app or any page file changes.
# The laptop that runs Terraform needs Node, zip and the AWS CLI.
resource "terraform_data" "page" {
  triggers_replace = [module.amplify.page_url, sha256(join("", local.page_files))]

  provisioner "local-exec" {
    command = "'${local.frontend}/deploy.sh' '${module.amplify.app_id}'"
  }
}
