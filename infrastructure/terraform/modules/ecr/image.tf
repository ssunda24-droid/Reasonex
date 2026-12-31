locals {
  backend = "${path.module}/../../../../backend"
  image_files = setunion(
    fileset(local.backend, "app/**/*.py"),
    ["Dockerfile", "pyproject.toml", "uv.lock"],
  )

  # Made from the code, so new code always gets a new tag and ECS starts new copies.
  image_tag = substr(sha256(join("", [
    for file in local.image_files : "${file}${filesha256("${local.backend}/${file}")}"
  ])), 0, 12)
}

# Builds and uploads the app image. The laptop that runs Terraform needs Docker and the AWS CLI.
resource "terraform_data" "image" {
  triggers_replace = "${aws_ecr_repository.this.repository_url}:${local.image_tag}"

  provisioner "local-exec" {
    command = "'${local.backend}/push.sh' '${self.triggers_replace}'"
  }
}
