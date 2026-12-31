<div align="center">

<img src="frontend/src/icon.svg" width="112" alt="Reasonex icon: a green arrow">

# Reasonex

**A semantic cache for AI answers that keeps working when an AWS region goes down.**

When a new question means the same as a saved one, Reasonex returns the saved answer instead of calling the AI model.

[![Release](https://img.shields.io/github/v/release/ssunda24-droid/Reasonex?style=flat-square&labelColor=22292e&color=cde6d3)](https://github.com/ssunda24-droid/Reasonex/releases)
![Last commit](https://img.shields.io/github/last-commit/ssunda24-droid/Reasonex?style=flat-square&labelColor=22292e&color=cde6d3)
[![License](https://img.shields.io/badge/license-MIT-cde6d3?style=flat-square&labelColor=22292e)](LICENSE)
![AWS regions](https://img.shields.io/badge/AWS_regions-2-f5d8c3?style=flat-square&labelColor=22292e)

![Python](https://img.shields.io/badge/Python-3.15-dcdcef?style=flat-square&logo=python&logoColor=white&labelColor=22292e)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-dcdcef?style=flat-square&logo=fastapi&logoColor=white&labelColor=22292e)
![React](https://img.shields.io/badge/React-19-dcdcef?style=flat-square&logo=react&logoColor=white&labelColor=22292e)
![Terraform](https://img.shields.io/badge/Terraform-1.10+-dcdcef?style=flat-square&logo=terraform&logoColor=white&labelColor=22292e)
![Docker](https://img.shields.io/badge/Docker-Compose-dcdcef?style=flat-square&logo=docker&logoColor=white&labelColor=22292e)

[Live page](https://reasonex.barath.fyi) · [Results](RESULTS.md) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API_CONTRACT.md) · [Changelog](CHANGELOG.md) · [Learnings](docs/LEARNINGS.md)

</div>

| A new question: the AI writes the answer | Asked in other words: the saved answer |
| :---: | :---: |
| ![The page after a miss: 1,250 ms](docs/images/miss.png) | ![The page after a hit: 168 ms](docs/images/hit.png) |

> [!NOTE]
> This is a learning project about cloud infrastructure, not a product. The live page is only online while the AWS regions are running.

## Results

Measured on AWS on 2026-12-31. Accuracy was measured on 2026-12-28 from a laptop, with the real embedding model.

| What | Result |
| --- | --- |
| Same question again | **66 ms** instead of 1,382 ms, about 20 times faster |
| Similar question | **191 ms**, about 7 times faster |
| Virginia switched off | **0 of 30** test questions failed, because the page switched to Oregon |
| Ten identical new questions at once | **1** AI call in each region |
| Wrong answers from the cache | **1** in 128 test questions, down from 16 |
| Saved questions per second | About **90**, in a short test with two small app copies |
| Whole app from zero | **16 minutes** with Terraform |

These are our own tests, not real traffic. [RESULTS.md](RESULTS.md) has all numbers and how we measured them.

## How it works

### One question

```mermaid
flowchart LR
    Q([Question]) --> S{Safe to<br/>cache?}
    S -- no --> B[Ask the AI<br/>and save nothing]
    S -- yes --> E{Same question<br/>saved?}
    E -- yes --> H([Saved answer])
    E -- no --> V{Same meaning<br/>saved?}
    V -- yes --> H
    V -- no --> L[Lock, then check<br/>the cache again]
    L --> A[Ask the AI<br/>and save the answer]
    B --> N([New answer])
    A --> N

    classDef hit fill:#cde6d3,stroke:#22292e,color:#22292e
    classDef miss fill:#f5d8c3,stroke:#22292e,color:#22292e
    classDef skip fill:#dcdcef,stroke:#22292e,color:#22292e
    classDef box fill:#f4f5f6,stroke:#22292e,color:#22292e
    class Q,S,E,V box
    class H hit
    class L,A,N miss
    class B skip
```

- **Same meaning** needs a similarity of at least 0.85. Extra checks catch many look-alikes, such as "S3 to EC2" and "EC2 to S3".
- **Safe to cache** leaves out questions about time, prices or a person's own data, because everyone shares one cache.
- **The lock** makes identical questions wait for one AI call instead of paying for several.

### Two regions

```mermaid
flowchart TB
    P[Web page<br/>Amplify] --> D[Route 53<br/>health checks]
    P -. "at once, if Virginia fails" .-> O
    D --> V
    D -. "about 3 minutes later" .-> O

    subgraph V[Virginia, us-east-1: primary]
        V1[Load balancer] --> V2[FastAPI<br/>2 Fargate copies]
        V2 --> V3[(Valkey<br/>cache)]
        V2 --> V4[Bedrock<br/>Titan and Nova]
    end
    subgraph O[Oregon, us-west-2: backup]
        O1[Load balancer] --> O2[FastAPI<br/>2 Fargate copies]
        O2 --> O3[(Valkey<br/>cache)]
        O2 --> O4[Bedrock<br/>Titan and Nova]
    end

    V2 --> T[(DynamoDB global table<br/>copied to both regions)]
    O2 --> T

    classDef box fill:#f4f5f6,stroke:#22292e,color:#22292e
    classDef data fill:#cde6d3,stroke:#22292e,color:#22292e
    class P,D,V1,V2,V4,O1,O2,O4 box
    class V3,O3,T data
    style V fill:none,stroke:#7d8a92
    style O fill:none,stroke:#7d8a92
```

- **The cache can be lost, the database keeps the answers.** Each region has its own Valkey. A rebuild fills it from DynamoDB without calling the AI: 19 answers took 0.1 seconds.
- **The page does not wait for DNS.** When Virginia returns an error, the page asks Oregon straight away. The shared address needs almost 3 minutes to move.
- **Costs are limited.** Each visitor can ask 10 questions a minute, and each region answers 200 a day.

[ARCHITECTURE.md](docs/ARCHITECTURE.md) explains the details, the failure cases and why we chose them.

## Built with

| Part | Technology |
| --- | --- |
| API | Python, FastAPI, Pydantic, boto3 |
| AI | Amazon Bedrock: Titan Text Embeddings V2 and Nova 2 Lite |
| Cache | ElastiCache for Valkey, with vector search |
| Database | DynamoDB global table |
| Running it | ECS Fargate, ECR, load balancer, Route 53, CloudWatch |
| Web page | React, Vite, AWS Amplify |
| Infrastructure | Terraform, Docker, Make |

## Run on a laptop

You need Docker, uv, Node and an AWS login, because answers come from the real Bedrock. Copy `.env.example` to `.env`, fill in the admin key, and log in with `aws login`.

```bash
make start   # databases
make api     # API, in its own terminal
make page    # web page, in its own terminal
make test    # all tests
```

Then ask "What is RAG?" and after that "Can you explain RAG?". The second one is a hit.

## Deploy to AWS

> [!WARNING]
> Two running regions cost about $5.20 a day by our estimate, even without visitors.

You need Docker, Node, zip, Terraform and the AWS CLI. Log in with `aws login`, and deploy from the latest `main`: Terraform uploads the code that is on your laptop.

```bash
make setup    # once per AWS account: state storage and admin key
make plan     # look at the changes first
make deploy   # asks "yes" for each part
```

For another AWS account, first change the account number in each `backend.tf` and use your own domain, which must already be in Route 53.

<details>
<summary><b>What <code>make deploy</code> does</b></summary>

<br>

It applies three setups in this order:

1. **`global`** creates the DynamoDB table and the Amplify app, then builds and uploads the web page.
2. **`us-east-1`**, then **`us-west-2`**, create everything else. Each one builds the app image, uploads it, and only then starts the app copies. New code gets a new image tag, so the copies are replaced.

After the first deploy, AWS can take a while to turn on HTTPS for the page. Until then, use the address from `terraform -chdir=infrastructure/terraform/environments/global output page_url`.

Applying `global` again uploads the page if its files changed. Merging alone does not update it. To upload it without Terraform, run this from the main folder:

```bash
./frontend/deploy.sh "$(terraform -chdir=infrastructure/terraform/environments/global output -raw amplify_app_id)"
```

The API addresses are in that script. Everyone can read them in the page, so never put a key there.

The app is not connected to GitHub, because that needs a GitHub token, which Terraform would save in its state.

</details>

<details>
<summary><b>Test the failover</b></summary>

<br>

```bash
make failover   # asks "yes" first
```

It turns on Virginia's failure switch, times how long the shared address takes to reach Oregon, and turns Virginia back on. Callers of the shared address get errors for a few minutes. If your laptop switches off in the middle, run `make recover`.

</details>

<details>
<summary><b>Delete everything</b></summary>

<br>

```bash
make destroy   # asks "yes" for each part
```

It deletes Oregon, then Virginia, then `global`. This cannot be undone. The regions cost almost all of the money. To keep the saved answers and metrics, answer "no" at `global`, which comes last.

It leaves the state storage, the admin keys and the domain.

</details>

## API

| Method and path | What it does | Admin key |
| --- | --- | :---: |
| `POST /v1/chat/completions` | Ask a question | |
| `GET /v1/metrics` | Hits, misses, response time and cost saved | |
| `POST /v1/cache/rebuild` | Fill the cache from DynamoDB | Yes |
| `POST /admin/simulate-failure` | Turn the failure switch of one region on or off | Yes |
| `GET /health` | For Route 53: 503 while the failure switch is on | |
| `GET /live` | For the load balancer: 200 while the app runs | |

```bash
curl https://api.reasonex.barath.fyi/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"question": "What is RAG?"}'
```

The [API contract](docs/API_CONTRACT.md) has every field and error code.

## Project structure

```text
backend/          FastAPI app and its tests
frontend/         React page
infrastructure/   Terraform: shared modules, and one setup each for global and both regions
benchmarks/       Accuracy, speed, load and failover tests
docs/             Architecture, API contract, evaluation, known limits and learnings
```

## Known limits

- The cache can still give a wrong answer when two different questions look alike.
- The check for private questions is a word list, so do not enter real private data.
- If a region stops replying instead of returning an error, the page waits up to 70 seconds and does not switch.

The [full list](docs/KNOWN_LIMITS.md) says when to fix each one.

## Releases

See [Releases](https://github.com/ssunda24-droid/Reasonex/releases) for the versions and the [changelog](CHANGELOG.md) for every change.

## Team

| | Built |
| --- | --- |
| [Smruthi Sundar](https://github.com/ssunda24-droid) | Semantic cache and AI gateway |
| [Barath Suresh](https://github.com/barathsuresh) | Data persistence, cache recovery and metrics |
| [Tharunya Sundar](https://github.com/TharunyaSundar) | Multi-region infrastructure and disaster recovery |

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to make a change, and [SECURITY.md](SECURITY.md) for how to report a security problem.

## License

[MIT](LICENSE). The fonts and libraries we use have their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
