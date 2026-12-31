"""Measures how the deployed app behaves when many requests arrive at once.

It sends 32 questions in total and needs 2 AI answers, so it costs less than a cent.
It stops at the first unexpected error. Give it a question nobody has asked yet, and
run it from the backend folder:

    uv run python ../benchmarks/load.py "What is a hash table?"
"""

import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx2

VIRGINIA = "https://use1.reasonex.barath.fyi"
OREGON = "https://usw2.reasonex.barath.fyi"
USERS = [1, 10, 25]
SECONDS = 10  # short, so AWS does not think the region is down


def send_together(address: str, question: str, count: int) -> list[httpx2.Response]:
    """Send the same question many times at the same moment."""
    barrier = Barrier(count)

    def send(_: int) -> httpx2.Response:
        with httpx2.Client(base_url=address, timeout=70) as client:
            client.get("/live").raise_for_status()  # connect first
            barrier.wait(timeout=30)
            return client.post("/v1/chat/completions", json={"question": question})

    with ThreadPoolExecutor(count) as pool:
        return list(pool.map(send, range(count)))


def wait_for_next_minute() -> None:
    """The app counts questions per minute, so each test needs its own minute."""
    time.sleep(61 - time.time() % 60)


def one_ai_call(address: str, question: str) -> None:
    replies = send_together(address, question, 10)
    if any(reply.status_code != 200 for reply in replies):
        raise SystemExit(f"Stopped: {[reply.status_code for reply in replies]}")
    results = [reply.json() for reply in replies]
    statuses = dict(Counter(result["cache_status"] for result in results))
    slowest = max(result["response_time_ms"] for result in results)
    print(f"| {results[0]['region']} | {statuses} | {slowest:,.0f} ms |")


def health_load(address: str, users: int) -> None:
    ends_at = time.monotonic() + SECONDS + 1

    def visit(_: int) -> list[float]:
        times = []
        with httpx2.Client(base_url=address, timeout=10) as client:
            client.get("/live").raise_for_status()  # connect first
            while time.monotonic() < ends_at:
                started = time.perf_counter()
                client.get("/health").raise_for_status()
                times.append((time.perf_counter() - started) * 1000)
        return times

    started = time.monotonic()
    with ThreadPoolExecutor(users) as pool:
        times = sorted(t for part in pool.map(visit, range(users)) for t in part)
    per_second = len(times) / (time.monotonic() - started)
    slow = times[int(len(times) * 0.95)]
    print(
        f"| {users} | {len(times):,} | {per_second:,.0f} | {statistics.median(times):,.0f} ms "
        f"| {slow:,.0f} ms | {times[-1]:,.0f} ms |"
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Give one question that nobody has asked yet.")
    question = sys.argv[1]

    print("\n| Users | Requests | Per second | Middle | 95% faster than | Slowest |")
    print("| --- | --- | --- | --- | --- | --- |")
    for users in USERS:
        health_load(OREGON, users)

    wait_for_next_minute()
    print("\n| Region | 10 identical questions at once | Slowest, in the app |")
    print("| --- | --- | --- |")
    for address in (VIRGINIA, OREGON):
        one_ai_call(address, question)

    wait_for_next_minute()
    codes = Counter(r.status_code for r in send_together(OREGON, question, 12))
    print(f"\n12 questions in one minute: {dict(codes)}")


if __name__ == "__main__":
    main()
