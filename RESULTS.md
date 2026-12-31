# Results

## Cache accuracy

Measured on 2026-12-28 with 128 test questions and the real Titan model. Half should be a hit and half should be a miss. Details are in [docs/EVALUATION.md](docs/EVALUATION.md).

| | Before (0.80, no checks) | Now (0.85, with checks) |
| --- | --- | --- |
| Right hits | 50 of 64 | 45 of 64 |
| Wrong hits | 16 | 1 |
| Hits that are right | 76% | 98% |

## Response time

Measured on 2026-12-28 with `benchmarks/latency.py`: 30 questions, one at a time, with the real AI. The API, Valkey and DynamoDB Local ran on a laptop. We will measure again on AWS.

| Result | Count | Middle | Fastest | Slowest |
| --- | --- | --- | --- | --- |
| Miss (AI wrote the answer) | 13 | 1,425 ms | 1,190 ms | 1,743 ms |
| Exact hit (same question) | 10 | 12 ms | 9 ms | 28 ms |
| Semantic hit (similar question) | 7 | 189 ms | 177 ms | 210 ms |

A semantic hit is slower than an exact hit because Titan must turn the question into numbers first.

## Failover

Measured on 2026-12-30 on AWS: one test, from one laptop, correct to about 2 seconds. We turned on Virginia's failure switch and checked the shared `api.` address.

| Step | Time | What visitors got |
| --- | --- | --- |
| Virginia fails, Oregon answers | 2 min 36 s | Errors |
| Virginia is back, and answers | 2 min 56 s | Answers from Oregon, no errors |

The web page did not ask Oregon by itself yet. Run the test again with `make failover`.
