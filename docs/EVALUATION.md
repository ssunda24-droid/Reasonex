# Evaluating the cache and the AI

How we check that Reasonex gives the right answer, what we found, and what we changed. Add a row to the history each time we run an evaluation.

## What we check

| Question | How | AI cost | Status |
| --- | --- | --- | --- |
| Does the cache reuse the right answer? | `benchmarks/accuracy.py` | Titan only, less than 1 cent | Done |
| Does the AI give the same facts each time? | Ask the same questions several times and compare | Nova, less than 10 cents for 30 calls | Not started |
| Does the code follow the cache rules? | `uv run pytest` with a fake AI | Free | Done |

A **wrong hit** is the worst result: the user gets the answer to a different question. A **missed hit** only means we call the AI again, so we would rather have a missed hit than a wrong one.

## How to run the accuracy test

```bash
cd backend
PYTHONPATH=. uv run python ../benchmarks/accuracy.py
```

It needs an AWS login. It does not read or change saved answers. The questions are in `benchmarks/datasets/questions.json`. Each group has:

- `saved`: a question that is already in the cache
- `same`: questions that should get its answer
- `different`: questions that look alike but need another answer

## History

| Date | Test questions | Threshold | Checks | Right hits | Wrong hits | Missed hits |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 | 80 | 0.80 | None | 27 of 40 | 2 | 13 |
| 2026-12-28 | 128 | 0.80 | None | 50 of 64 | 16 | 14 |
| 2026-12-28 | 128 | **0.85** | **Meaning checks** | **45 of 64** | **1** | **19** |

The second and third rows use the same questions, so they show what the fix did. We added harder questions after the first run.

## What we found and changed

### Swapped and opposite questions got the wrong answer

We first saw this with temperature. "How do I convert Fahrenheit to Celsius?" got the answer to "How do I convert Celsius to Fahrenheit?". We then tried more questions and found the same problem:

| Question | Saved question | Similarity | Before | Now |
| --- | --- | --- | --- | --- |
| How do I convert Fahrenheit to Celsius? | How do I convert Celsius to Fahrenheit? | 0.82 | Wrong hit | Miss |
| What is the formula for Fahrenheit to Celsius? | What is the formula for Celsius to Fahrenheit? | 0.90 | Wrong hit | Miss |
| How do I translate French to English? | How do I translate English to French? | 0.93 | Wrong hit | Miss |
| How do I copy a file from EC2 to S3? | How do I copy a file from S3 to EC2? | 0.98 | Wrong hit | Miss |
| Can you explain RAG? | What is RAG? | 0.91 | Right hit | Right hit |

**Why it happens:** an embedding describes the overall meaning. Swapped questions have the same words and topic, so their numbers are nearly the same.

**Why a higher threshold is not enough:** the wrong S3 match (0.98) scores higher than the right RAG match (0.91). No threshold can block the first and allow the second.

We added `has_different_meaning` in `backend/app/cache/matching.py`. Before the cache reuses a similar answer, it looks for:

1. **Swapped sides:** "S3 to EC2" and "EC2 to S3".
2. **Opposite words:** "pros" and "cons", "enable" and "disable".
3. **Only one negative question:** "Why use it?" and "Why not use it?"

If it finds one, we count a miss and ask the AI.

### The threshold went from 0.80 to 0.85

| Threshold | Right hits | Wrong hits | Wrong hits without the checks | Missed hits |
| --- | --- | --- | --- | --- |
| 0.80 | 50 of 64 | 2 | 16 | 14 |
| **0.85** | **45 of 64** | **1** | **10** | **19** |
| 0.90 | 35 of 64 | 1 | 9 | 29 |

0.90 has the same number of wrong hits as 0.85, but finds fewer good matches. The trade-off for 0.85 is 5 fewer right hits than 0.80.

## Techniques we used

### To choose the right saved answer (this is what we improved)

This fix did not use prompting. The mistake happened before the AI was asked, so a better prompt could not have fixed it.

| Technique | What it does |
| --- | --- |
| Semantic search | Titan turns each question into numbers, and we find the closest saved question |
| Threshold tuning | We compared limits from 0.70 to 0.95 on test questions and picked 0.85 |
| Rule-based checks after the search | Simple code rejects a close match if the meaning is swapped or opposite |

### To write the answer (unchanged)

The AI gets a **zero-shot prompt**: instructions only, with no example answers. Our rules go in the system prompt, and the user's question is sent separately. The code is in `backend/app/inference/bedrock.py`.

> Answer the question clearly in at most 150 words. Write in the language with this code: en.

| Setting | Value | Why |
| --- | --- | --- |
| Temperature | 0 | Keeps answers steady instead of creative |
| Longest answer | 800 tokens | Limits the cost of one answer |

An answer that was cut off, blocked or empty is never saved. We have not compared different prompts yet.

## Known problems

- **"When was the telephone invented?" still gets the answer to "Who invented the telephone?"** (similarity 0.93). The checks do not compare question words such as who and when.
- The opposite words come from a list, so a pair that is not in the list can still get through.
- We wrote the questions ourselves, and chose the checks and threshold using them. Real questions may give worse results.
- Only English was tested.
- **"How do I copy a file from S3 to EC2?" and "How do I copy a file to S3 from EC2?" still share an answer** (similarity 0.97). The swap check looks at the words around "to", but does not understand "from".
- "How do I upgrade Python 2 to Python 3?" can miss a good match, because "Python" is on both sides of "to". The answer is still right, but we pay for the AI again.

## Future improvement: few-shot prompting

Few-shot prompting means showing the AI a few examples before the real question. We could use it to ask Nova whether two similar questions need the same answer:

```text
Do these two questions need the same answer? Reply only YES or NO.

Q1: How do I convert Celsius to Fahrenheit?
Q2: How do I convert Fahrenheit to Celsius?
Reply: NO

Q1: What is RAG?
Q2: Can you explain RAG?
Reply: YES

Q1: Who invented the telephone?
Q2: When was the telephone invented?
Reply:
```

It could catch mistakes that are not in our word list, such as who and when.

**Why not now:**

- **Speed:** every similar match would have to wait for an AI call. The cache is meant to avoid those calls.
- **Cost:** our current checks are free. This would add a small cost to every similar match.
- **Little to gain today:** only 1 wrong hit is left in our 128 test questions.
- **Less predictable:** our rules always give the same result. An AI reply may not.

**When to try it:** if real questions show more wrong hits that simple rules cannot catch. Run the same test questions with and without it, and compare wrong hits, speed and cost.

## Next

- Check that the AI gives the same facts when asked the same question several times.
- Run the accuracy test again if the embedding model, threshold, checks or questions change.
