# Reasonex
Multi-region semantic cache for LLM applications

## Deploy with Terraform

Log in with `aws login`, then apply in this order. You need Node, zip and Docker on your laptop.

1. **`environments/global`** creates the DynamoDB table and the Amplify app, then builds and uploads the web page.
2. **`environments/us-east-1`** and **`environments/us-west-2`** create everything else. They read the page address from step 1, so the API accepts calls from it. For a new region, apply with `desired_count=0`, upload the app image, then apply with two copies.

Before step 2, the admin key must exist in SSM as `/reasonex/admin-key` in each region.

### The web page

Applying `global` again uploads the page if its files changed. Merging alone does not update it. To upload it without Terraform, run this from the main folder:

```bash
./frontend/deploy.sh "$(terraform -chdir=infrastructure/terraform/environments/global output -raw amplify_app_id)"
```

The API addresses are in that script. Everyone can read them in the page, so never put a key there.

The app is not connected to GitHub, because that needs a GitHub token, which Terraform would save in its state.

The first page, <https://reasonex.amplify.app>, was made by hand (Amplify, us-east-2). It updates when we merge to `main`. It is not in Terraform, so `terraform destroy` does not remove it.
