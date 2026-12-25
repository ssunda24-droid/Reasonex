# Member 2 — Distributed Data Persistence & Cache Recovery

## Objective

Ensure cached knowledge survives failures and remains recoverable across AWS regions.

Read the root `AGENTS.md` before starting. All shared architecture, coding, Git, AWS and safety rules apply to this workstream.

## Responsibilities

| Area | Responsibilities |
| --- | --- |
| AI | Embedding persistence, model compatibility and recovered response validation |
| Valkey | Cache reconstruction using persisted records |
| DynamoDB | Data modeling, durable cache storage, Global Tables and request logs |
| Backend | Persistence layer, data consistency and cache rebuild endpoint |
| Frontend | Aggregate metrics and cache statistics |
| AWS | DynamoDB Global Tables and associated IAM policies |
| Testing | Replication lag, data consistency, cache recovery and expired entries |

## Folder ownership

```text
backend/app/
├── api/
│   └── cache.py
├── persistence/
│   ├── dynamodb.py
│   └── repository.py
└── recovery/
    └── rebuild.py

frontend/src/components/Metrics/

infrastructure/terraform/modules/
└── dynamodb/

backend/tests/
├── test_persistence.py
└── test_recovery.py
```

Shared ownership:

```text
backend/app/api/metrics.py
backend/app/analytics/
backend/app/contracts/
```

## Implementation tasks

### Phase 1 — Contracts

- [ ] Agree on the cache entry schema with Member 1.
- [ ] Define the DynamoDB partition and sort keys.
- [ ] Define persistence and retrieval interfaces.
- [ ] Define the request metrics schema.
- [ ] Define the cache reconstruction interface.
- [ ] Agree on the regional failure switch storage with Member 3.

### Phase 2 — Local implementation

- [ ] Configure DynamoDB Local using Docker Compose.
- [ ] Implement the DynamoDB client and repository.
- [ ] Implement durable cache entry storage and retrieval.
- [ ] Implement request metrics storage.
- [ ] Implement cache entry expiration handling.
- [ ] Implement cache reconstruction using saved embeddings.
- [ ] Validate embedding model and dimensions during reconstruction.
- [ ] Make reconstruction idempotent.
- [ ] Prevent concurrent reconstruction jobs within the same region.
- [ ] Implement the cache rebuild endpoint.
- [ ] Implement aggregate metrics retrieval with the shared analytics module.

### Phases 3 and 4 — AWS deployment (Virginia, then Oregon)

- [ ] Create the DynamoDB Terraform module.
- [ ] Configure a Global Table with replicas in Virginia and Oregon.
- [ ] Configure on-demand capacity and TTL where applicable.
- [ ] Configure least-privilege DynamoDB IAM permissions.
- [ ] Coordinate global Terraform state with Member 3.
- [ ] Verify records written in Virginia become available in Oregon.
- [ ] Reconstruct Oregon's Valkey cache from replicated records.

### Phase 5 — Web page

- [ ] Build the Metrics component using React and JavaScript.
- [ ] Connect the component to `/v1/metrics`.
- [ ] Display total requests, hits, misses and hit rate.
- [ ] Display response latency and estimated net cost savings.
- [ ] Handle loading and error states.

Do not create a separate dashboard page or charts.

## API ownership

`POST /v1/cache/rebuild`

Reload the serving region's Valkey cache using valid records from DynamoDB. Require an admin key.

`GET /v1/metrics`

Return aggregate metrics across all application instances and regions. This endpoint is a shared responsibility.

## Data storage

### Cache records

Persist the information required to reconstruct a cache entry without calling Bedrock.

| Attribute | Purpose |
| --- | --- |
| Cache ID | Unique cache entry identifier |
| Question | Original question |
| Answer | Previously generated response |
| Embedding | Saved vector |
| Embedding model | Model compatibility |
| Embedding dimensions | Vector compatibility |
| AI model | Answer-generation model |
| Language | Language isolation |
| Created at | Creation timestamp |
| Expires at | Cache expiration |
| Origin region | Region where the record was created |

### Request metrics

| Attribute | Purpose |
| --- | --- |
| Request ID | Unique request identifier |
| Cache status | Exact hit, semantic hit, miss or bypass |
| Cache ID | Matched entry, if applicable |
| Similarity score | Semantic match score |
| Response time | End-to-end latency |
| Embedding cost | Estimated embedding cost |
| Inference cost | Estimated answer-generation cost |
| Baseline cost | Estimated cost without caching |
| Net cost saved | Baseline cost minus actual model costs |
| Serving region | Region processing the request |
| Timestamp | Request time |

Finalize physical table names, keys and indexes during the contracts phase.

## Cache reconstruction flow

1. Validate the admin key.
2. Acquire a regional reconstruction lock.
3. Read cache records from the local DynamoDB replica.
4. Skip expired or incompatible records.
5. Insert or update valid entries in the local Valkey index using Member 1's cache insertion interface.
6. Preserve the remaining TTL of each entry.
7. Record the number of restored, skipped and failed entries.
8. Release the reconstruction lock.
9. Return the reconstruction summary.

## Recovery rules

- DynamoDB is the durable source of truth for cached answers.
- Valkey is the regional fast-access cache.
- Global Tables replicate DynamoDB records, not Valkey indexes.
- Cache reconstruction must never call Bedrock.
- Repeated reconstruction must not create duplicate entries.
- Expired records must not be restored even if DynamoDB has not physically deleted them.
- If a cache write fails, follow the error handling rules in `AGENTS.md`.
- Do not double-count replicated request records when aggregating metrics.

## Dependencies

| Dependency | Provided by |
| --- | --- |
| Shared schemas and interfaces | Everyone |
| Embedding model configuration | Member 1 |
| Valkey schema and insertion interface | Member 1 |
| Regional ECS deployment | Member 3 |
| Global Terraform configuration | Member 3 |

Use sample embeddings and mock Valkey implementations until Member 1's cache implementation is available.

## Testing

- [ ] Cache records can be saved and retrieved.
- [ ] Saved embeddings retain their original dimensions.
- [ ] Expired records are excluded from reconstruction.
- [ ] Incompatible embeddings are excluded.
- [ ] Running reconstruction twice does not create duplicates.
- [ ] Concurrent rebuild requests return the appropriate conflict response.
- [ ] Rebuilding the cache does not call Bedrock.
- [ ] Records written in Virginia become available in Oregon.
- [ ] Request metrics are aggregated without double-counting.

## Metrics to contribute (Phase 6)

| Metric | Measurement |
| --- | --- |
| Cache reconstruction time | Time required to restore valid cache entries |
| Reconstruction success rate | Successfully restored entries divided by eligible entries |
| Replication lag | Observed time between source write and replica visibility |
| Data consistency | Compare source and replicated records |
| Recovery point | Identify records missing after simulated failure |
| Reconstruction throughput | Entries restored per second |

## Definition of done

- Cache entries are persisted in DynamoDB.
- DynamoDB records are replicated between Virginia and Oregon.
- Oregon's empty Valkey cache can be reconstructed from replicated records.
- Reconstruction does not generate new embeddings or answers.
- Rebuilding twice produces no duplicate entries.
- Aggregate metrics are available through the API and frontend.
- Persistence and recovery tests pass.
- Benchmark results are contributed to `RESULTS.md`.

## Out of scope

- DynamoDB Streams.
- Lambda-based replication processing.
- Continuous Valkey synchronization.
- Automatic background cache warming.
- Cache explorer pages.
- Real-time reconstruction progress.