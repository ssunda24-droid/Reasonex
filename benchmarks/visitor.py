"""Measures what a visitor of the web page notices while Virginia is down.

It asks 5 times while all is well, waits until Virginia is switched off, and then asks
every 10 seconds. It switches to Oregon the same way as frontend/src/services/api.js.
Start it from the backend folder, then run "make failover" in another terminal. It
stops when Virginia is back:

    uv run python ../benchmarks/visitor.py "What is a hash table?"

The question must be saved in both regions already, so this needs no AI answers.
"""

import statistics
import sys
import time

import httpx2

SHARED = "https://api.reasonex.barath.fyi"
OREGON = "https://usw2.reasonex.barath.fyi"
SECONDS_BETWEEN_QUESTIONS = 10  # the app allows 10 questions a minute
NORMAL_QUESTIONS = 5  # asked first, to compare with
LONGEST_WAIT_SECONDS = 1800


def ask(client: httpx2.Client, question: str) -> tuple[str, float]:
    """Ask like the web page. Return who answered and the milliseconds it took."""
    started = time.perf_counter()
    path, body = "/v1/chat/completions", {"question": question}
    way = "directly"
    try:
        try:
            response = client.post(SHARED + path, json=body)
        except httpx2.TimeoutException:
            raise
        except httpx2.HTTPError:
            response = None  # no reply at all, so the page asks Oregon
        if response is None or response.status_code == 503:
            way = "after Virginia refused"
            response = client.post(OREGON + path, json=body)
        response.raise_for_status()
        result = response.json()
        who = f"{result['region']} {way}, {result['cache_status']}"
    except httpx2.HTTPError as error:
        who = f"ERROR {type(error).__name__}"
    return who, (time.perf_counter() - started) * 1000


def wait_for_failure(client: httpx2.Client) -> None:
    print("Waiting for Virginia to be switched off...", flush=True)
    stop_at = time.monotonic() + LONGEST_WAIT_SECONDS
    while time.monotonic() < stop_at:
        try:
            if client.get(f"{SHARED}/health").status_code == 503:
                return
        except httpx2.HTTPError:
            return
        time.sleep(1)
    raise SystemExit("Virginia was not switched off, so there is nothing to measure.")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Give one question that is saved in both regions.")
    times: dict[str, list[float]] = {}
    failed_over = False
    back = 0
    with httpx2.Client(timeout=70) as client:
        for number in range(100):  # never more, because of the daily limit
            if number == NORMAL_QUESTIONS:
                wait_for_failure(client)
            who, milliseconds = ask(client, sys.argv[1])
            print(
                f"{time.strftime('%H:%M:%S')} {milliseconds:6,.0f} ms  {who}",
                flush=True,
            )
            times.setdefault(who, []).append(milliseconds)
            failed_over = failed_over or not who.startswith("us-east-1")
            back = back + 1 if failed_over and who.startswith("us-east-1") else 0
            if back == 3:
                break
            time.sleep(SECONDS_BETWEEN_QUESTIONS)

    print("\n| Who answered | Questions | First | Middle | Slowest |")
    print("| --- | --- | --- | --- | --- |")
    for who, t in times.items():
        print(
            f"| {who} | {len(t)} | {t[0]:,.0f} ms | {statistics.median(t):,.0f} ms "
            f"| {max(t):,.0f} ms |"
        )


if __name__ == "__main__":
    main()
