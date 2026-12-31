# Results

## Cache accuracy

Measured on 2026-12-28 with 128 test questions and the real Titan model. Half should be a hit and half should be a miss. Details are in [docs/EVALUATION.md](docs/EVALUATION.md).

| | Before (0.80, no checks) | Now (0.85, with checks) |
| --- | --- | --- |
| Right hits | 50 of 64 | 45 of 64 |
| Wrong hits | 16 | 1 |
| Hits that are right | 76% | 98% |

## Response time

Measured on 2026-12-28 with `benchmarks/latency.py`: 30 questions, one at a time, with the real AI. The API, Valkey and DynamoDB Local ran on a laptop.

| Result | Count | Middle | Fastest | Slowest |
| --- | --- | --- | --- | --- |
| Miss (AI wrote the answer) | 13 | 1,425 ms | 1,190 ms | 1,743 ms |
| Exact hit (same question) | 10 | 12 ms | 9 ms | 28 ms |
| Semantic hit (similar question) | 7 | 189 ms | 177 ms | 210 ms |

A semantic hit is slower than an exact hit because Titan must turn the question into numbers first.

### On AWS

Measured on 2026-12-31 with the same script against Virginia, from one laptop over the internet.

| Result | Count | Middle | Fastest | Slowest | Middle, inside the app |
| --- | --- | --- | --- | --- | --- |
| Miss (AI wrote the answer) | 12 | 1,382 ms | 1,114 ms | 2,036 ms | 1,288 ms |
| Exact hit (same question) | 11 | 66 ms | 64 ms | 212 ms | 1 ms |
| Semantic hit (similar question) | 7 | 191 ms | 171 ms | 310 ms | 115 ms |

An exact hit is about 20 times faster than a miss. Most of its time is the trip over the internet.

## Hit rate and cost saved

Read from `/v1/metrics` on 2026-12-31, after the response time test. These are our own test questions, many of them repeated on purpose. Real visitors would give other numbers.

| | |
| --- | --- |
| Questions | 52 |
| Hits | 27 (16 exact, 11 semantic) |
| Misses | 22 |
| Not cached | 3 |
| Hit rate, without the not cached ones | 55% |
| Estimated cost saved | $0.0144 |

## Failover

Measured on 2026-12-30 on AWS: one test, from one laptop, correct to about 2 seconds. We turned on Virginia's failure switch and checked the shared `api.` address.

| Step | Time | What visitors got |
| --- | --- | --- |
| Virginia fails, Oregon answers | 2 min 36 s | Errors |
| Virginia is back, and answers | 2 min 56 s | Answers from Oregon, no errors |

The web page did not ask Oregon by itself yet.

### With the page switching by itself

Measured on 2026-12-31 on AWS: one run of `make failover`, from one laptop, with the web page open.

| Step | Shared `api.` address | Failed checks |
| --- | --- | --- |
| Virginia fails, Oregon answers | 2 min 47 s | 76 |
| Virginia is back, and answers | 2 min 15 s | 0 |

**The web page did not wait for that.** It got its first answer from Oregon more than 2 minutes before the shared address moved. The database shows three answers from Oregon in that time.

### What a visitor notices

Measured on 2026-12-31 on AWS with `benchmarks/visitor.py` during a second run of `make failover`. The script asked one saved question every 10 seconds and switched regions the same way as the web page. The shared address took 2 min 47 s to move to Oregon and 2 min 15 s to move back, the same as in the first run.

| Who answered | Questions | Middle | Slowest |
| --- | --- | --- | --- |
| Virginia, before and after | 8 | 194 ms | 247 ms |
| Oregon, after Virginia refused | 17 | 324 ms | 371 ms |
| Oregon, after the shared address moved | 13 | 140 ms | 160 ms |

None of the 30 questions during the failover failed. The first one took 202 ms. Virginia was switched off on purpose, so it refused quickly. We did not test a region that stops replying.

## Many requests at once

Measured on 2026-12-31 on AWS with `benchmarks/load.py`, from one laptop over the internet. This is `/health` in Oregon, not questions. Each row ran for about 10 seconds, with no errors.

| Users | Requests | Per second | Middle | 95% faster than | Slowest |
| --- | --- | --- | --- | --- | --- |
| 1 | 242 | 22 | 44 ms | 53 ms | 100 ms |
| 10 | 2,394 | 217 | 45 ms | 49 ms | 104 ms |
| 25 | 3,139 | 281 | 88 ms | 155 ms | 337 ms |

### Real questions

Measured on 2026-12-31 on AWS with `benchmarks/question_load.py`, against the two app copies in Oregon. We raised the question limit in Oregon for a few minutes, and then put it back. All 570 questions were answered.

| Questions | Users | Asked | Per second | Middle | 95% faster than | Slowest | Middle in the app |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Saved | 1 | 50 | 19 | 49 ms | 52 ms | 63 ms | 1.2 ms |
| Saved | 10 | 200 | 85 | 70 ms | 205 ms | 427 ms | 1.5 ms |
| Saved | 25 | 300 | 93 | 158 ms | 518 ms | 910 ms | 4.9 ms |
| New | 10 | 20 | 6 | 1,400 ms | 1,757 ms | 1,757 ms | 1,348 ms |

From 10 to 25 users, the number per second hardly grew, but the wait more than doubled. So this setup answers about 90 saved questions per second. Each row took only a few seconds, so this is a short burst and not a long test. We did not find out what the limit is caused by.

The 20 new answers cost an estimated $0.0084. These 570 questions are also in the live totals of `/v1/metrics`, so its hit rate now looks better than normal use.

### Same question, and the limit

Ten identical new questions at the same moment made 1 AI call in Virginia and 1 in Oregon. The other 9 in each region were exact hits.

We also asked 12 questions within one minute. 10 were answered and 2 got a 429, as the limit says.

## Cache rebuild

Measured on 2026-12-31 on AWS. After the response time test in Virginia, we rebuilt Oregon's cache from the database.

| Restored | Skipped | Failed | Time in the app |
| --- | --- | --- | --- |
| 19 answers | 0 | 0 | 105 ms |

Then we asked Oregon 3 questions that only Virginia had answered before. All 3 were exact hits, without calling the AI.

## Rebuild from zero

Measured on 2026-12-31 on AWS, one time. We destroyed everything Terraform manages, checked that nothing was left, and built it again. We ran the same Terraform steps as `make destroy` and `make deploy`, one at a time.

| Setup | Destroy | Build, until the app copies were healthy |
| --- | --- | --- |
| `global` (database and web page) | 2 min 7 s | 2 min 30 s |
| Virginia | 11 min 19 s | 6 min 46 s |
| Oregon | About 28 min, because we had to run it twice | 6 min 49 s |
| **Everything** | 31 min, partly at the same time | 16 min |

After the build, all three plans said "No changes". On the new page we got a miss, an exact hit, a similar hit and a not cached answer from Virginia. Oregon answered on its own address, and both regions showed the same totals.
