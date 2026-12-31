#!/usr/bin/env bash
# Builds the app image and uploads it to one region. Terraform runs this.
# Usage: ./push.sh <repository_url>:<tag>
set -euo pipefail

image=${1:?Usage: ./push.sh <repository_url>:<tag>}
registry=${image%%/*}
repository=${image#*/}
region=$(cut -d. -f4 <<< "$registry")
cd "$(dirname "$0")"

# A tag can never be replaced, so an image that is already there is the right one.
if aws ecr describe-images --region "$region" --repository-name "${repository%:*}" \
  --image-ids "imageTag=${image##*:}" > /dev/null 2>&1; then
  echo "This image is already in $region."
  exit 0
fi

aws ecr get-login-password --region "$region" | docker login --username AWS --password-stdin "$registry"
# Our app copies on AWS use ARM processors.
docker build --platform linux/arm64 -t "$image" .
docker push "$image"
