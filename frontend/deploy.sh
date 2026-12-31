#!/usr/bin/env bash
# Builds the web page and uploads it to Amplify. Log in with "aws login" first.
# Usage: ./deploy.sh <amplify_app_id>
set -euo pipefail

app_id=${1:?Usage: ./deploy.sh <amplify_app_id>}
cd "$(dirname "$0")"

# Vite copies these into the page. Everyone can read them, so never add a key.
export VITE_API_URL=https://api.reasonex.barath.fyi
export VITE_BACKUP_API_URL=https://usw2.reasonex.barath.fyi

npm ci
npm test
npm run build

folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
(cd dist && zip -qr "$folder/page.zip" .) # index.html must be at the top of the zip

read -r job_id upload_url < <(aws amplify create-deployment --region us-east-1 \
  --app-id "$app_id" --branch-name main --query '[jobId,zipUploadUrl]' --output text)
curl -fsS -T "$folder/page.zip" -H 'Content-Type: application/zip' "$upload_url"
aws amplify start-deployment --region us-east-1 \
  --app-id "$app_id" --branch-name main --job-id "$job_id" \
  --query 'jobSummary.status' --output text
