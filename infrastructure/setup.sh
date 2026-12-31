#!/usr/bin/env bash
# Creates what Terraform needs before its first run. Safe to run again.
# Usage: ./setup.sh <region>...
set -euo pipefail

bucket="reasonex-terraform-state-$(aws sts get-caller-identity --query Account --output text)"
if [[ $(aws s3api list-buckets --query "Buckets[?Name=='$bucket'].Name" --output text) == "$bucket" ]]; then
  echo "The state storage already exists."
else
  aws s3api create-bucket --region us-east-1 --bucket "$bucket" > /dev/null
  echo "Created the state storage."
fi
# Old versions let us recover from a broken state.
aws s3api put-bucket-versioning --bucket "$bucket" --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket "$bucket" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

missing=()
for region in "$@"; do
  found=$(aws ssm describe-parameters --region "$region" --query 'Parameters[].Name' --output text \
    --parameter-filters Key=Name,Values=/reasonex/admin-key)
  if [[ -z $found ]]; then missing+=("$region"); else echo "The admin key already exists in $region."; fi
done
if [[ ${#missing[@]} -eq 0 ]]; then exit 0; fi

# Typed by hand and never shown, so it stays out of Terraform's state and the shell history.
read -rsp "Admin key for ${missing[*]} (at least 32 characters, the same in every region): " key
echo
if [[ ${#key} -lt 32 ]]; then echo "That key is too short." >&2; exit 1; fi
for region in "${missing[@]}"; do
  printf %s "$key" | aws ssm put-parameter --region "$region" --name /reasonex/admin-key \
    --type SecureString --value file:///dev/stdin > /dev/null
  echo "Saved the admin key in $region."
done
