# Results

## Cache accuracy

Measured on 2026-12-28 with 128 test questions and the real Titan model. Half should be a hit and half should be a miss. Details are in [docs/EVALUATION.md](docs/EVALUATION.md).

| | Before (0.80, no checks) | Now (0.85, with checks) |
| --- | --- | --- |
| Right hits | 50 of 64 | 45 of 64 |
| Wrong hits | 16 | 1 |
| Hits that are right | 76% | 98% |
