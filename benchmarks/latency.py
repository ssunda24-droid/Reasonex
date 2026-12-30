"""Compares how fast hits and misses are.

It asks real questions through the API, so start the backend first. Then run this
from the backend folder. Add another address to test AWS:

    uv run python ../benchmarks/latency.py http://localhost:8000

A miss calls the AI model, so one run costs a few cents at most.
"""

import json
import statistics
import sys
import time
from pathlib import Path

import httpx2

QUESTIONS_FILE = Path(__file__).parent / "datasets" / "questions.json"
TOPICS = 10  # each topic asks 3 questions, so 30 in total
LONGEST_WAIT_SECONDS = 60  # a longer wait means the daily limit is used up
NAMES = {
    "miss": "Miss (AI wrote the answer)",
    "exact_hit": "Exact hit (same question)",
    "semantic_hit": "Semantic hit (similar question)",
}


def ask(client: httpx2.Client, question: str) -> dict:
    """Ask one question. Return the reply, with the time we waited for it."""
    while True:
        started = time.perf_counter()
        response = client.post("/v1/chat/completions", json={"question": question})
        total_ms = (time.perf_counter() - started) * 1000
        if response.status_code != 429:
            response.raise_for_status()
            return response.json() | {"total_ms": total_ms}

        # We asked too fast. The API tells us how long to wait.
        wait = int(response.headers["Retry-After"])
        if wait > LONGEST_WAIT_SECONDS:
            raise SystemExit("The daily question limit is used up. Try again tomorrow.")
        print(f"  Rate limit reached, waiting {wait} seconds...")
        time.sleep(wait)


def main() -> None:
    address = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    groups = json.loads(QUESTIONS_FILE.read_text())[:TOPICS]

    replies = []
    # One client keeps the connection open, like a browser does.
    with httpx2.Client(base_url=address, timeout=70) as client:
        client.get("/live").raise_for_status()  # connect first, so it is not timed
        for number, group in enumerate(groups, start=1):
            print(f"Topic {number} of {len(groups)}")
            # New question, then the same one, then one with the same meaning.
            for question in (group["saved"], group["saved"], group["same"][0]):
                replies.append(ask(client, question))

    print(f"\n{address}, region {replies[0]['region']}, {len(replies)} questions\n")
    print(
        "| Result | Count | Middle time | Fastest | Slowest | Middle time in the app |"
    )
    print("| --- | --- | --- | --- | --- | --- |")
    # Group by what really happened, not by what we expected.
    for status, name in NAMES.items():
        found = [reply for reply in replies if reply["cache_status"] == status]
        if not found:
            print(f"| {name} | 0 | - | - | - | - |")
            continue
        totals = [reply["total_ms"] for reply in found]
        in_app = [reply["response_time_ms"] for reply in found]
        print(
            f"| {name} | {len(found)} | {statistics.median(totals):,.0f} ms "
            f"| {min(totals):,.0f} ms | {max(totals):,.0f} ms "
            f"| {statistics.median(in_app):,.0f} ms |"
        )

    if any(reply["cache_status"] == "bypass" for reply in replies):
        print("\nSome questions skipped the cache. Is Valkey running?")
    if not any(reply["cache_status"] == "miss" for reply in replies):
        print("\nEvery answer was already saved. Run this again after they expire.")


if __name__ == "__main__":
    main()
