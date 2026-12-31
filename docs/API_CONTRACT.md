# API contract

The exact models are in `backend/app/contracts/schemas.py`. If this file and the code disagree, the code is right and this file must be fixed. Change either one only after all three members agree.

## Endpoints

| Method and path | Send | Success (200) | Admin key | Owner |
| --- | --- | --- | --- | --- |
| `POST /v1/chat/completions` | `ChatRequest` | `ChatResponse` | No | Member 1 |
| `GET /v1/metrics` | Nothing | `MetricsTotals` | No | Shared |
| `POST /v1/cache/rebuild` | Nothing | `RebuildResult` | Yes | Member 2 |
| `GET /live` | Nothing | `HealthResponse` | No | Member 3 |
| `GET /health` | Nothing | `HealthResponse` | No | Member 3 |
| `POST /admin/simulate-failure` | `FailureSwitchRequest` | `FailureSwitchState` | Yes | Member 3 |

Admin endpoints read the key from the `X-Admin-Key` header. The web page must never contain this key.

Rebuild and the failure switch act only on the region that receives the request. Call them on that region's own HTTPS address, not the shared one.

## Examples

### Ask a question

`POST /v1/chat/completions`

```json
{"question": "Can you explain RAG?"}
```

```json
{
  "request_id": "req-123",
  "answer": "RAG stands for retrieval-augmented generation...",
  "cache_status": "semantic_hit",
  "similarity_score": 0.93,
  "response_time_ms": 85.2,
  "net_cost_saved": 0.0004,
  "region": "us-east-1"
}
```

- `cache_status` is `exact_hit`, `semantic_hit`, `miss` or `bypass`.
- `similarity_score` is `null` unless the status is `semantic_hit`.
- The backend chooses the AI model and language. Sending them returns 422.

### Get the totals

`GET /v1/metrics`

```json
{
  "total_requests": 7,
  "exact_hits": 2,
  "semantic_hits": 1,
  "misses": 3,
  "bypasses": 1,
  "average_response_time_ms": 120.5,
  "net_cost_saved": 0.0012,
  "popular_questions": [{"question": "What is RAG?", "times_asked": 3}]
}
```

`popular_questions` has at most 3 items, most asked first. It only contains questions from our approved list in `backend/app/analytics/popular.py`, never what a visitor typed. It is empty until one of them is asked.

Hit rate = (`exact_hits` + `semantic_hits`) / (`total_requests` - `bypasses`). Show 0 when there is nothing to divide by.

### Rebuild the cache

`POST /v1/cache/rebuild`

```json
{"region": "us-west-2", "restored": 40, "skipped": 3, "failed": 0, "duration_ms": 910.4}
```

### Turn the failure switch on or off

`POST /admin/simulate-failure`

```json
{"enabled": true}
```

```json
{"region": "us-east-1", "enabled": true}
```

While the switch is on, every endpoint in that region except `/live` and this one returns 503 and closes the connection.

### Health checks

`GET /live` and `GET /health`

```json
{"status": "ok", "region": "us-east-1"}
```

## Errors

Every error uses this shape:

```json
{"error": {"code": "question_too_long", "message": "Your question is too long.", "request_id": "req-123"}}
```

| Status | `code` | When |
| --- | --- | --- |
| 400 | `bad_request` | The request is not valid JSON or makes no sense |
| 401 | `unauthorized` | The admin key is missing or wrong |
| 404 | `not_found` | The item or address does not exist |
| 409 | `rebuild_running` | A cache rebuild is already running |
| 413 | `question_too_long` | The question is too long |
| 422 | `invalid_input` | A field is missing, unknown or has the wrong type |
| 429 | `too_many_requests` | Too many requests. Includes a `Retry-After` header. |
| 500 | `internal_error` | An unexpected error in our code |
| 502 | `ai_error` | Bedrock returned an error or an unusable answer |
| 503 | `unavailable` | The failure switch is on, or a service we need is unavailable or busy |
| 504 | `timeout` | Bedrock or the database took too long |