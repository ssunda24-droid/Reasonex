# Member 1 — Semantic Cache & AI Gateway

## Objective

Reduce LLM inference calls, response latency and costs through semantic caching.

Read the root `AGENTS.md` before starting. All shared architecture, coding, Git, AWS and safety rules apply to this workstream.

## Responsibilities

| Area | Responsibilities |
| --- | --- |
| AI | Bedrock embeddings, LLM inference, cosine similarity and similarity thresholds |
| Valkey | Vector indexing, exact-match caching, semantic search, TTL and eviction |
| Backend | Query orchestration, cache validation, hit/miss handling and distributed request deduplication |
| Frontend | Playground, answer display, cache status, similarity score and response time |
| AWS | ElastiCache, Bedrock integration and associated IAM policies |
| Testing | Cache correctness, concurrent requests and false cache hits |

## Folder ownership

```text
backend/app/
├── api/
│   └── chat.py
├── cache/
│   ├── client.py
│   ├── matching.py
│   ├── safety.py
│   └── locking.py
└── inference/
    ├── embeddings.py
    ├── bedrock.py
    └── gateway.py

frontend/src/components/Playground/

infrastructure/terraform/modules/
├── elasticache/
└── bedrock-iam/

backend/tests/
├── test_cache.py
└── test_inference.py

benchmarks/
└── accuracy.py
```

## Implementation tasks

### Phase 1 — Contracts

- [ ] Agree on the chat request and response schemas.
- [ ] Define the cache entry schema with Member 2.
- [ ] Define cache lookup, insertion and persistence interfaces.
- [ ] Agree on embedding model, dimensions and metadata.
- [ ] Define cache statuses: exact hit, semantic hit, miss and bypass.

### Phase 2 — Local implementation

- [ ] Configure a local Valkey instance with vector search support.
- [ ] Implement the Bedrock embedding client.
- [ ] Implement the Bedrock text generation client.
- [ ] Create the Valkey vector index.
- [ ] Implement exact-match lookup before embedding generation.
- [ ] Implement semantic search using cosine similarity.
- [ ] Make the similarity threshold and TTL configurable.
- [ ] Keep cached answers separate by AI model and language.
- [ ] Detect time-sensitive and personal questions and bypass the cache.
- [ ] Implement distributed locking for concurrent identical requests.
- [ ] Implement query orchestration.
- [ ] Integrate Member 2's persistence interface.
- [ ] Record request metrics using the shared analytics interface.

### Phases 3 and 4 — AWS deployment (Virginia, then Oregon)

- [ ] Verify the selected Bedrock models are available in both regions.
- [ ] Verify the selected ElastiCache engine and node type support vector search.
- [ ] Create the reusable ElastiCache Terraform module.
- [ ] Create least-privilege Bedrock IAM policies.
- [ ] Coordinate regional networking and ECS integration with Member 3.
- [ ] Verify cache behavior in both AWS regions.

### Phase 5 — Web page

- [ ] Build the Playground component using React and JavaScript.
- [ ] Connect the component to the chat endpoint.
- [ ] Display the generated or cached answer.
- [ ] Display cache status, similarity score when applicable and response time.
- [ ] Handle loading and error states.

Do not create a separate page or navigation.

## API ownership

`POST /v1/chat/completions`

The endpoint accepts a question and returns a cached or generated answer according to the shared API contract.

## Cache rules

- Perform exact-match lookup before generating embeddings.
- Filter semantic matches by AI model and language.
- Never reuse expired or incompatible cache entries.
- Bypass cache lookup and insertion for time-sensitive and personal questions.
- On a cache miss, acquire a distributed lock and recheck the cache before generating an answer.
- Release locks safely, including when an error occurs.
- If Valkey is unavailable, follow the cache bypass rules in `AGENTS.md`.
- Never expose AWS credentials or internal service errors.

## Dependencies

| Dependency | Provided by |
| --- | --- |
| Shared schemas and interfaces | Everyone |
| DynamoDB persistence interface | Member 2 |
| Request metrics storage | Member 2 |
| VPC, subnets and security groups | Member 3 |
| ECS deployment and task roles | Member 3 |

Use mock persistence and metrics implementations until the real implementations are available.

## Testing

- [ ] A new question produces a cache miss.
- [ ] An identical question produces an exact hit.
- [ ] A paraphrased question produces a semantic hit.
- [ ] An unrelated question produces a miss.
- [ ] Expired entries are not reused.
- [ ] Answers are not reused across AI models or languages.
- [ ] Time-sensitive questions bypass the cache.
- [ ] Personal questions bypass the cache.
- [ ] Ten concurrent identical cacheable requests within one region produce only one successful answer-generation call under normal operating conditions.
- [ ] Valkey failure triggers the configured fallback behavior.
- [ ] Bedrock failures return the correct error response.

## Metrics to contribute (Phase 6)

| Metric | Measurement |
| --- | --- |
| Cache hit rate | Exact and semantic hits divided by cache-eligible requests |
| Semantic cache accuracy | Correct semantic matches divided by evaluated semantic hits |
| Incorrect matches | Number of incorrectly reused answers |
| LLM calls avoided | Answer-generation calls avoided through cache hits |
| Estimated net cost savings | Baseline inference cost minus actual inference and embedding costs |
| Response latency | Compare cache hits and misses |

## Definition of done

- "What is RAG?" produces a cache miss.
- "Can you explain RAG?" produces a semantic hit.
- Repeating "What is RAG?" produces an exact hit.
- Only one answer-generation call is required for these three requests.
- Cache safety and concurrency tests pass.
- The Playground component works with the shared API.
- ElastiCache and Bedrock IAM modules are ready for regional deployment.
- Benchmark results are contributed to `RESULTS.md`.

## Out of scope

- Multiple embedding providers.
- Streaming LLM responses.
- Automatic threshold optimization.
- Advanced cache eviction algorithms.
- Detailed request trace visualization.
- Cross-region distributed locking.