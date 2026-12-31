# Reasonex
Multi-region semantic cache for LLM applications

Run `make` to see all short commands.

## Run on a laptop

You need Docker, uv and Node. Copy `.env.example` to `.env`, fill in the admin key, and log in with `aws login`, because answers come from the real Bedrock.

```bash
make start   # databases
make api     # API, in its own terminal
make page    # web page, in its own terminal
make test    # all tests
```

## Deploy to AWS

You need Docker, Node, zip, Terraform and the AWS CLI. Log in with `aws login`, and deploy from the latest `main`: Terraform uploads the code that is on your laptop.

```bash
make setup    # once per AWS account: state storage and admin key
make plan     # look at the changes first
make deploy   # asks "yes" for each part
```

`make deploy` applies three setups in this order:

1. **`global`** creates the DynamoDB table and the Amplify app, then builds and uploads the web page.
2. **`us-east-1`**, then **`us-west-2`**, create everything else. Each one builds the app image, uploads it, and only then starts the app copies. New code gets a new image tag, so the copies are replaced.

For another AWS account, first change the account number in each `backend.tf`. The domain must already be in Route 53.

### Test the failover

```bash
make failover   # asks "yes" first
```

It turns on Virginia's failure switch, times how long Oregon takes to answer, and turns Virginia back on. Visitors get errors for a few minutes. If your laptop switches off in the middle, run `make recover`.

### Delete everything

```bash
make destroy   # asks "yes" for each part
```

It deletes Oregon, then Virginia, then `global`. This cannot be undone. The regions cost almost all of the money. To keep the saved answers and metrics, answer "no" at `global`, which comes last.

It leaves the state storage, the admin keys, the domain and the hand-made web page.

### The web page

The page is at <https://reasonex.barath.fyi>. After the first deploy, AWS can take a while to turn on HTTPS for it. Until then, use the address from `terraform -chdir=infrastructure/terraform/environments/global output page_url`.

Applying `global` again uploads the page if its files changed. Merging alone does not update it. To upload it without Terraform, run this from the main folder:

```bash
./frontend/deploy.sh "$(terraform -chdir=infrastructure/terraform/environments/global output -raw amplify_app_id)"
```

The API addresses are in that script. Everyone can read them in the page, so never put a key there.

The app is not connected to GitHub, because that needs a GitHub token, which Terraform would save in its state.

The first page, <https://reasonex.amplify.app>, was made by hand (Amplify, us-east-2). It updates when we merge to `main`. It is not in Terraform, so `terraform destroy` does not remove it.
