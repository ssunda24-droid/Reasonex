"""Measures how many questions per second the deployed app answers in Oregon.

It sends 570 questions, and at most 20 of them need the AI. The normal limit of 10
questions a minute stops this test, so it needs a higher limit in Oregon first:
QUESTIONS_PER_MINUTE and QUESTIONS_PER_DAY. Run it from the backend folder:

    uv run python ../benchmarks/question_load.py
"""

import itertools
import statistics
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx2

OREGON = "https://usw2.reasonex.barath.fyi"
SAVED = [  # Oregon must have these in its cache already
    "What is RAG?",
    "What is Docker?",
    "What is DNS?",
    "What is a load balancer?",
    "What is a hash table?",
    "How do I create a Git branch?",
    "How does photosynthesis work?",
    "How do I reverse a list in Python?",
    "What is the capital of Australia?",
    "What are the advantages of microservices?",
]
TOPICS = "gravity magnetism erosion recursion inflation osmosis democracy evaporation"
TOPICS += " friction encryption compilation photography meditation origami fermentation"
TOPICS += " calligraphy archaeology linguistics thermodynamics jazz"
NEW = [f"What is {topic}?" for topic in TOPICS.split()]
SAVED_TESTS = [(1, 50), (10, 200), (25, 300)]  # users, questions


def run(name: str, users: int, questions: list[str]) -> None:
    """Share the questions between the users, who all ask at the same time."""
    codes: Counter[str] = Counter()

    def ask_all(mine: list[str]) -> list[tuple[float, float]]:
        times = []
        with httpx2.Client(base_url=OREGON, timeout=70) as client:
            client.get("/live").raise_for_status()  # connect first
            for question in mine:
                started = time.perf_counter()
                reply = client.post("/v1/chat/completions", json={"question": question})
                total = (time.perf_counter() - started) * 1000
                if reply.status_code != 200:
                    codes[str(reply.status_code)] += 1
                    continue
                codes[reply.json()["cache_status"]] += 1
                times.append((total, reply.json()["response_time_ms"]))
        return times

    started = time.monotonic()
    with ThreadPoolExecutor(users) as pool:
        parts = pool.map(ask_all, [questions[i::users] for i in range(users)])
        times = [t for part in parts for t in part]
    seconds = time.monotonic() - started
    if not times:
        raise SystemExit(f"Stopped, nothing was answered: {dict(codes)}")
    total = sorted(t for t, _ in times)
    print(
        f"| {name} | {users} | {len(times) / seconds:,.0f} "
        f"| {statistics.median(total):,.0f} ms | {total[int(len(total) * 0.95)]:,.0f} ms "
        f"| {total[-1]:,.0f} ms | {statistics.median(a for _, a in times):,.1f} ms "
        f"| {dict(codes)} |",
        flush=True,
    )
    if name == "Saved" and set(codes) != {"exact_hit"}:
        raise SystemExit("Stopped: a saved question was not an exact hit.")


def main() -> None:
    print(
        "| Questions | Users | Per second | Middle | 95% faster than | Slowest "
        "| Middle in the app | Results |\n| --- | --- | --- | --- | --- | --- | --- | --- |"
    )
    for users, count in SAVED_TESTS:
        run("Saved", users, list(itertools.islice(itertools.cycle(SAVED), count)))
    run("New", 10, NEW)


if __name__ == "__main__":
    main()
