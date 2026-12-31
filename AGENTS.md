# Reasonex

A semantic cache for AI answers. When a new question means the same as a saved one, return the saved answer instead of calling the AI model. It runs in two AWS regions, so if the main one fails, the backup takes over.

**We are building this in one 6-hour day.** Choose the simplest option that works. Do not add features that are not listed here.

## Stack
- Python, FastAPI, Pydantic, boto3, pytest
- Amazon Bedrock: the latest Titan text embeddings model and one small, current text model, both set in config
- ElastiCache for Valkey, node-based, with vector search
- DynamoDB global table, ECS Fargate, ECR, load balancer (ALB), Route 53, CloudWatch
- React and JavaScript for one web page, hosted on AWS Amplify
- Docker Compose for local work, Terraform for all AWS resources. It also runs `frontend/deploy.sh`, which uploads the web page to Amplify, and `backend/push.sh`, which uploads the app image to ECR. The `Makefile` runs these in order

## Project purpose

Reasonex is an educational cloud engineering and distributed systems playground, not a production product.

The primary objective is to gain hands-on experience with AWS infrastructure, semantic caching, distributed data persistence, containerized deployments, observability and disaster recovery.

The frontend is a simple playground for experimenting with and visualizing backend behavior.

- Use a single shared cache.
- Process each question independently.
- Do not implement customer identifiers, tenant isolation or customer management.
- Do not implement user registration, login, profiles or account management.
- Do not implement conversation history, chat sessions or personalized responses.
- Protect administrative operations and limit API usage to prevent unexpected AWS charges.
- Prioritize infrastructure functionality, distributed systems concepts, testing and measurable results over frontend polish.
- Document architectural decisions, trade-offs, failures and lessons learned.



## Versions
- Always use the latest stable version of every language, library, Docker image, Terraform provider and AWS engine. No beta or preview versions.
- Check the official docs or package registry for the latest version. Do not rely on memory.
- Commit the dependency and Terraform provider lock files, so all our laptops and both regions run the same versions.
- If the latest version does not work with something else we use, choose the newest one that does and tell me why.
- Use the same embedding model and size in both regions. If either changes, the saved embeddings must be created again.

## Repository structure

Use a monorepo with a modular FastAPI backend, React frontend and Terraform infrastructure. Organize modules by responsibility so all three members can develop independently.

```text
reasonex/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── exceptions.py
│   │   │   └── security.py
│   │   ├── contracts/
│   │   │   ├── schemas.py
│   │   │   └── interfaces.py
│   │   ├── api/
│   │   │   ├── chat.py
│   │   │   ├── cache.py
│   │   │   ├── metrics.py
│   │   │   ├── health.py
│   │   │   └── admin.py
│   │   ├── cache/
│   │   │   ├── client.py
│   │   │   ├── matching.py
│   │   │   ├── safety.py
│   │   │   └── locking.py
│   │   ├── inference/
│   │   │   ├── embeddings.py
│   │   │   ├── bedrock.py
│   │   │   └── gateway.py
│   │   ├── persistence/
│   │   │   ├── dynamodb.py
│   │   │   └── repository.py
│   │   ├── recovery/
│   │   │   └── rebuild.py
│   │   ├── availability/
│   │   │   ├── health.py
│   │   │   └── failure.py
│   │   ├── analytics/
│   │   │   ├── metrics.py
│   │   │   └── costs.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_cache.py
│   │   ├── test_inference.py
│   │   ├── test_persistence.py
│   │   ├── test_recovery.py
│   │   ├── test_availability.py
│   │   └── test_api.py
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Playground/
│   │   │   ├── Metrics/
│   │   │   ├── RegionStatus/
│   │   │   └── shared/
│   │   ├── services/             # Shared API client
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── infrastructure/
│   └── terraform/
│       ├── modules/
│       │   ├── elasticache/
│       │   ├── bedrock-iam/
│       │   ├── dynamodb/
│       │   ├── networking/
│       │   ├── ecr/
│       │   ├── ecs/
│       │   ├── alb/
│       │   ├── route53/
│       │   └── cloudwatch/
│       └── environments/
│           ├── global/
│           ├── us-east-1/
│           └── us-west-2/
├── benchmarks/
│   ├── datasets/
│   ├── accuracy.py
│   ├── latency.py
│   └── failover.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_CONTRACT.md
│   ├── LEARNINGS.md
│   └── KNOWN_LIMITS.md
├── .github/
│   └── pull_request_template.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── AGENTS.md
├── CHANGELOG.md
├── README.md
└── RESULTS.md
```

### Repository rules

- Keep the backend as a modular monolith. Do not create separate microservices.
- Keep API routes lightweight. Delegate business logic to the appropriate module.
- Define shared Pydantic schemas and service interfaces in `backend/app/contracts` before implementing individual modules.
- Keep AWS service integrations separate from business logic.
- Use dependency injection and mock implementations to allow parallel development.
- Keep configuration, security and exception handling in `backend/app/core`.
- Keep unit and integration tests in `backend/tests`.
- Keep accuracy, latency and failover evaluation scripts in `benchmarks`.
- Use React with JavaScript and Vite for the frontend. Do not introduce TypeScript.
- Build one frontend page using independently developed components. Do not introduce separate pages or navigation.
- Keep reusable Terraform modules separate from regional and global environment configurations.
- Coordinate changes to shared files, contracts, dependencies and infrastructure.
- Create files only when required by the current task. This structure is a guide, not a requirement to create every file immediately.
- Do not introduce additional modules, services or features outside the six-hour MVP scope.

## Team responsibilities

Divide the implementation into three workstreams. Each member owns their feature across backend, AWS infrastructure, frontend and testing.

| Member | Workstream | Implementation guide |
| --- | --- | --- |
| Member 1 | Semantic Cache & AI Gateway | `docs/MEMBER_1_SEMANTIC_CACHE.md` |
| Member 2 | Distributed Data Persistence & Cache Recovery | `docs/MEMBER_2_DATA_RECOVERY.md` |
| Member 3 | Multi-Region Infrastructure & Disaster Recovery | `docs/MEMBER_3_DISASTER_RECOVERY.md` |

All members must follow this file and the shared contracts in `docs/API_CONTRACT.md`.

Member-specific documents define individual implementation tasks, dependencies, deliverables and completion criteria.

Analytics, benchmarking, integration and shared contracts remain collective responsibilities.


## Request flow

1. Accept a standalone question from the playground.
2. Resolve the language and AI model from backend configuration.
3. Check whether the question is safe to cache.
4. If unsafe, bypass cache lookup and insertion, call Bedrock directly and record a cache bypass.
5. Check Valkey for an exact match within the same AI model and language.
6. If no exact match exists, generate an embedding.
7. Search Valkey for the closest compatible saved question.
8. If the similarity exceeds the configured threshold, the entry is not expired and the answer is safe to reuse, return the cached answer.
9. Otherwise, acquire a distributed lock, recheck the cache, call Bedrock if still necessary, and save the answer and embedding to DynamoDB and Valkey.
10. Return the answer, cache status, response time, estimated net cost savings and serving region.
11. Record request metrics.

The application does not maintain conversation history. Every question is processed independently.


## Endpoints
- `POST /v1/chat/completions`: ask a question
- `GET /v1/metrics`: hits, misses, response time, cost saved, totalled across all app copies
- `POST /v1/cache/rebuild`: reload Valkey from DynamoDB (admin key required)
- `GET /live`: always 200 while the app runs. The load balancer checks this.
- `GET /health`: returns 200, or 503 when the failure switch is on. Route 53 checks this.
- `POST /admin/simulate-failure`: turn the failure switch on or off for one region (admin key required)

Every answer includes hit or miss, response time and the serving region. When the failure switch is on, everything except `/live` and the switch itself returns 503 and closes the connection. Store the switch per region, so turning it on in Virginia does not affect Oregon.

## Phases
Work only on approved phases and assigned tasks. After the shared contracts are merged, members may develop independent tasks in parallel using mocks where necessary. Integration and deployment must follow the phase completion checks.
1. **Contracts.** Done: shared models and the cache interface are merged.
2. **Laptop.** Done: "What is RAG?" then "Can you explain RAG?" gives a cache hit locally.
3. **Virginia (us-east-1).** Done: the same test passes on the public HTTPS address.
4. **Oregon (us-west-2).** Done: after a rebuild, Oregon returns an answer that was saved in Virginia.
5. **Failover and web page.** Done: with Virginia's failure switch on, the Amplify page shows answers coming from Oregon.
6. **Measure.** Done: hit rate, wrong matches, response time, cost saved and recovery time are written to `RESULTS.md`.

## Not today
Dashboard charts, user login, GitHub Actions, Locust, live cache sync between regions.

## Safety rules for the cache
- Never share answers across AI models or languages.
- Never cache questions that depend on time, such as today, now, latest, prices or weather.
- Never cache questions about a specific person or their private data, such as "my account" or "my order". Everyone shares one cache.
- Ten identical questions at the same moment must make only one AI call.
- The rebuild uses saved embeddings, never calls Bedrock, and is safe to run twice.
- Use distributed locking in Valkey to deduplicate concurrent identical requests across app copies within a region.
- The deduplication guarantee does not apply when Valkey is unavailable and the cache is bypassed.

## Error handling
Handle every expected failure with a specific exception and the right status code. Use shared FastAPI exception handlers, so all endpoints behave the same way.

| Code | When |
| --- | --- |
| 400 | The request is not valid JSON or makes no sense |
| 401 | The admin key is missing or wrong |
| 404 | The item or address does not exist |
| 409 | A cache rebuild is already running |
| 413 | The question is too long |
| 422 | A field is missing or has the wrong type |
| 429 | Too many requests. Include a `Retry-After` header. |
| 500 | An unexpected error in our code |
| 502 | Bedrock returned an error or an unusable answer |
| 503 | The failure switch is on, or a service we need is unavailable or busy |
| 504 | Bedrock or the database took too long |

- Return every error as `{"error": {"code": "...", "message": "...", "request_id": "..."}}`, with a message a user can understand.
- Never show stack traces, AWS error details or keys to the user. Log the full error with the same `request_id`.
- If Valkey is down, skip the cache and call Bedrock. If saving an answer fails, still return the answer and log the failure.
- Set a timeout on every AWS call. Retry only temporary errors, at most twice, with a short and growing wait.
- Never use an empty `except` or hide an error without logging it.
- The web page shows a clear message for each kind of error and never goes blank.
- Write a test for each status code our endpoints return.

## Web page rules
- One page only: a question box, the answer with hit or miss, response time and region, and totals from `/v1/metrics`.
- Read the API address from an environment variable. Never put the admin key or any AWS key in the page.
- The API must use HTTPS and allow browser calls (CORS) only from addresses set in config.

## AWS rules
- Maintain separate Terraform states for each region and a shared state for global resources.
- Coordinate Terraform changes between members. Never provision duplicate resources.
- Verify Bedrock model availability, Valkey vector search compatibility, domain ownership and HTTPS certificate requirements before deployment.
- Never run `terraform apply` or `terraform destroy` without my approval. Show a short summary of the plan first.
- Never commit AWS keys, passwords, `.env` files or Terraform state.
- The region is always a variable.
- No NAT gateways. Use `cache.t4g.small`, and two app copies per region at 0.5 vCPU and 1 GB.
- The app accepts traffic only from the load balancer. Valkey accepts traffic only from the app.
- Give the app only the permissions it needs.

## How to work
- For any task that touches more than one file, show a short plan first.
- Change only the folders the task needs. Ask before changing `backend/app/contracts`.
- Write tests for the main path and the safety rules. Run them before saying a task is done.
- When something fails, read the logs and explain the cause before changing code.
- If the same fix fails twice, stop and give me two options.
- After each task, explain the AWS services used in two or three simple sentences.

## Keep these documents up to date
Update them in the same pull request as the change, without being asked. Check all three before opening a pull request and after every deployment.

| File | When to update it |
| --- | --- |
| `CHANGELOG.md` | Every pull request and every deployment: one line, newest first |
| `docs/LEARNINGS.md` | Something broke, surprised us or took much longer than expected: what happened, and what we do now |
| `docs/KNOWN_LIMITS.md` | A change adds a limit or shortcut, or leaves something untested. Remove the entry when it is fixed |

- Write only what really happened or was measured. Say so when a number is an estimate.
- Use short, simple sentences. If there is nothing to add to the last two files, leave them alone.
- This repository is public. Never write keys, AWS account numbers or personal details in them.
- If two pull requests both add a changelog line, keep both lines.

## Git rules
- Never commit to `main`. Create a branch named after the task, such as `cache-matching` or `infra-network`.
- Keep each pull request to one task, so a teammate can review it in 10 minutes.
- Before opening a pull request, pull the latest `main` into the branch and run the tests.
- Fill in the pull request template. For AWS changes, include a short summary of `terraform plan`.
- Never merge a pull request yourself. A teammate reviews and approves it first.
- Never force push.