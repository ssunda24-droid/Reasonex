# Architecture

How Reasonex is built, what happens when something fails, and why we chose it. The [README](../README.md#how-it-works) has the two overview diagrams. This document has the details.

## Overview

Each region is a complete copy of the app. The regions share only the database, the web page and DNS.

| Part | Where | Job |
| --- | --- | --- |
| Web page | Amplify | Asks the question and shows the result. Asks Oregon when Virginia returns 503 or cannot be reached |
| DNS | Route 53 | `api.` goes to Virginia, or to Oregon when Virginia is unhealthy. `use1.` and `usw2.` always go to one region |
| Load balancer | Each region | Ends HTTPS and shares requests between the app copies |
| App | Each region, 2 copies on ECS Fargate, 0.5 vCPU and 1 GB each | All the logic, in one FastAPI app |
| Cache | Each region, one `cache.t4g.small` Valkey server | Saved answers, vector search, locks and question counts |
| AI | Bedrock | Titan turns a question into 1,024 numbers. Nova writes the answer |
| Database | DynamoDB global table | Permanent copy of answers, metrics and the failure switches |
| Logs | CloudWatch, each region | App logs, kept for 7 days |

## The app

One app with clear parts, not separate services. The routes in `api/` stay small and call the other parts.

| Folder in `backend/app` | Job |
| --- | --- |
| `contracts` | Shared data models and interfaces. Written first, so three people could work at the same time |
| `api` | The endpoints |
| `inference` | `gateway.py` runs the whole request flow. The other files call Bedrock |
| `cache` | Safety rules, matching, Valkey and locks |
| `persistence` | DynamoDB |
| `recovery` | The cache rebuild |
| `availability` | The failure switch |
| `analytics` | Costs and the "Most asked" list |
| `core` | Settings, errors, admin key and question limits |

The gateway only knows the interfaces, not Valkey or Bedrock. So the tests can use fakes, and need no AWS account.

## What happens to a question

1. **Failure switch.** If it is on, the app returns 503.
2. **Question limits.** Over the limit returns 429, also for saved answers.
3. **Safety check.** Questions about time, prices or a person skip the cache completely.
4. **Exact match.** The key is made from the AI model, the language and the question. This needs no AI.
5. **Similar match.** Titan turns the question into numbers, and Valkey finds the closest saved question. It must have a similarity of at least 0.85 and pass the meaning checks.
6. **Lock, then ask the AI.** See below.
7. **Save.** The answer goes to Valkey before the lock is released. DynamoDB and the metrics are saved after the reply, so a slow database does not keep the user waiting.

Saved answers expire after one day.

### Many identical questions at once

```mermaid
sequenceDiagram
    participant A as Request A
    participant B as Request B
    participant V as Valkey
    participant N as Nova
    A->>V: Take the lock
    V-->>A: Yes
    B->>V: Take the lock
    V-->>B: No, wait
    A->>N: Ask the question
    N-->>A: Answer
    A->>V: Save the answer, release the lock
    B->>V: Look again
    V-->>B: Saved answer
```

- The lock is in Valkey, so it works across both app copies in a region.
- It ends by itself after 60 seconds, so a crashed app cannot hold it forever.
- A waiting request looks every 0.1 seconds, and gives up with a 504 after 20 seconds.
- If the AI call fails, the waiting requests fail too. Otherwise each of them would try the AI in turn.

## Data

### DynamoDB

One table with two keys. `pk` says what kind of item it is, and `sk` says which one.

| Item | `pk` | `sk` | Expires |
| --- | --- | --- | --- |
| Saved answer, with its numbers | `CACHE` | Cache ID | After one day |
| Metric of one request | `METRIC` | Request ID | Never |
| Failure switch | `SWITCH` | Region | Never |

Each request writes its own metric item. With a shared counter, two regions could overwrite each other and lose counts.

### Valkey

| Key starts with | Content |
| --- | --- |
| `answer:` | Question, answer and numbers, with a vector index over them |
| `lock:` | One lock for each question being answered, and one for the rebuild |
| `limit:` | Question counts per visitor and minute, and per region and day |

### Cache rebuild

`POST /v1/cache/rebuild` reads all saved answers from DynamoDB and puts them into this region's Valkey.

- It never calls the AI, because the numbers are saved with each answer.
- It skips expired answers, and answers made with another embedding model.
- It is safe to run twice: the same cache ID replaces the same entry.
- Only one rebuild can run in a region. A second one gets a 409.

## Network

Each region has its own network across two availability zones.

```mermaid
flowchart LR
    I([Internet]) -- "HTTPS 443" --> L

    subgraph PUB[Public subnets]
        L[Load balancer] -- "HTTP, app port" --> A[App copies]
    end
    subgraph PRI[Private subnets, no internet]
        C[(Valkey)]
    end

    A -- "TLS 6379" --> C
    A -- "HTTPS 443" --> W[Bedrock, DynamoDB,<br/>other AWS services]

    classDef box fill:#f4f5f6,stroke:#22292e,color:#22292e
    classDef data fill:#cde6d3,stroke:#22292e,color:#22292e
    class I,L,A,W box
    class C data
    style PUB fill:none,stroke:#7d8a92
    style PRI fill:none,stroke:#7d8a92
```

The app copies have public addresses so they can reach AWS without a NAT gateway, which costs money all day. Their firewall accepts traffic only from the load balancer. Valkey accepts traffic only from the app.

## When something fails

| What fails | What happens |
| --- | --- |
| One app copy | The load balancer stops using it, and ECS starts a new one |
| A bad deploy | ECS keeps the old copies and goes back to them |
| Valkey | The app skips the cache and asks the AI. Identical questions are no longer combined, and each copy counts the question limits by itself |
| DynamoDB, while saving | The user still gets the answer. The failure is logged |
| Bedrock is busy or slow | At most two retries, then a 503 or 504 with a clear message |
| Bedrock returns an error or a cut-off answer | A 502. The answer is not saved |
| A whole region | Oregon takes over, see below |

### Region failover

There are two ways to Oregon:

| | How | Time in our test |
| --- | --- | --- |
| **The web page** | Asks Oregon itself when Virginia returns 503 or cannot be reached | The first answer took 202 ms |
| **Everyone else** | Route 53 moves `api.` to Oregon | 2 min 47 s |

Route 53 is slow because it checks every 30 seconds and needs three failures in a row. After that, computers may remember the old address for a while.

There are two health addresses on purpose. `/live` tells the load balancer that the app runs. `/health` tells Route 53 if the region should get visitors. With only one, a failure test would make ECS restart healthy app copies.

The failure switch is saved per region in DynamoDB. If the app cannot read it, it counts as off, so a database problem does not switch off a region.

## Security

- **Admin key:** in SSM Parameter Store, encrypted. ECS gives it to the app when it starts, so it is not in Terraform's state.
- **Permissions:** the app can only call our two AI models, and read and write items in our table. It cannot delete items or change the table.
- **Encryption:** HTTPS to the load balancer, TLS to Valkey, and Valkey also encrypts stored data. Traffic from the load balancer to the app is plain HTTP inside our network.
- **Browsers:** only our web page may call the API (CORS). This does not stop other programs.
- **Cost:** 10 questions a minute for each visitor, 200 a day for each region, and at most 800 tokens for each answer.
- **Privacy:** "Most asked" shows only questions from our own approved list, never what a visitor typed.

## Infrastructure

Terraform creates everything except the state storage, the admin keys and the domain. There are three setups with separate states:

| Setup | Creates |
| --- | --- |
| `global` | DynamoDB table with its copy in Oregon, and the web page |
| `us-east-1` | Everything for Virginia |
| `us-west-2` | The same for Oregon |

Both regions use the same modules, so they stay alike. `global` comes first, because the regions need its database permission and the page address. An error in one region's setup cannot damage the other's state.

The image tag comes from the content of the backend files. New code gets a new tag, and ECS then replaces the app copies.

## Decisions

| Decision | Why | What it costs us |
| --- | --- | --- |
| Separate caches, shared database | The regions do not depend on each other, and it is simple | After a failover, some questions miss the first time |
| One Valkey server per region | Cheaper, and DynamoDB can fill it again | If it fails, answers are slower until it is back |
| The page switches regions itself | Visitors do not wait for DNS | Each question takes a little longer while Virginia is down, until DNS has moved |
| No switch after a timeout | Virginia may still be answering, and we could pay twice | If a region goes silent, the page waits up to 70 seconds and shows an error |
| Similarity of 0.85 plus meaning checks | A wrong answer is worse than a slower one | More missed hits: 45 instead of 50 of 64 |
| Word lists for the safety check | Free, fast and easy to test | They miss some private questions |
| Save to DynamoDB after the reply | Faster answers | A crash at that moment loses the permanent copy |
| Public addresses instead of a NAT gateway | Saves money | We depend on the firewall rules |
| Backup region always running | It can answer at once | About half of the daily cost |

All limits are in [KNOWN_LIMITS.md](KNOWN_LIMITS.md), and all measurements in [RESULTS.md](../RESULTS.md).
