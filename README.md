# Reasonex
Multi-region semantic cache for LLM applications

## Web page on AWS Amplify

The page is live at <https://reasonex.amplify.app>. We connect Amplify in the console, not with Terraform, because the owner of this repository must approve its access to GitHub in a browser.

To set it up again:

1. The repository owner installs the [Amplify GitHub app](https://github.com/apps/aws-amplify-us-east-1/installations/new) for this repository only.
2. In Amplify (us-east-1), create an app from GitHub with these settings:

   | Setting | Value |
   | --- | --- |
   | Branch | `main` |
   | Root directory | `frontend` |
   | Install command | `npm ci` |
   | Build command | `npm run build` |
   | Output directory | `dist` |
   | `VITE_API_URL` | `https://api.reasonex.barath.fyi` |
   | `VITE_BACKUP_API_URL` | `https://usw2.reasonex.barath.fyi` |

3. If the page gets a new address, add it to `allowed_origins` in both regions and apply Terraform. Until then, the API refuses calls from it.

The variables are copied into the page when it is built, so redeploy after changing them. Everyone can read them, so never put a key there.

`terraform destroy` does not remove the page. Delete the app in Amplify.
