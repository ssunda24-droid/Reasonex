# Reasonex
Multi-region semantic cache for LLM applications

## Web page on AWS Amplify

Terraform creates the Amplify app, in `infrastructure/terraform/environments/global`. It is not connected to GitHub, because that needs a GitHub token, which Terraform would save in its state. So merging to `main` does not update the page. Someone uploads it with a script.

To publish the page, log in with `aws login`, then run this from the main folder:

```bash
./frontend/deploy.sh "$(terraform -chdir=infrastructure/terraform/environments/global output -raw amplify_app_id)"
```

The API addresses are in that script. Everyone can read them in the page, so never put a key there.

After creating the app for the first time, add its `page_url` output to `allowed_origins` in both regions and apply them. Until then, the API refuses calls from the page.

The first page, <https://reasonex.amplify.app>, was made by hand in the console. It is not in Terraform, so `terraform destroy` does not remove it.
