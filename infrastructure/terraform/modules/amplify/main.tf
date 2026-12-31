# Hosts the web page. It is not connected to GitHub, because Terraform would need a
# GitHub token and would save it in the state file. frontend/deploy.sh uploads the page.

resource "aws_amplify_app" "this" {
  name     = var.name
  platform = "WEB" # only static files, no server
}

resource "aws_amplify_branch" "main" {
  app_id      = aws_amplify_app.this.id
  branch_name = "main"
  stage       = "PRODUCTION"
}
