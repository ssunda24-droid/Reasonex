"""Breaks Virginia on purpose, and measures how long Oregon takes to answer.

Visitors get errors for a few minutes. Log in with "aws login", then run this from
the main folder:

    make failover

It always turns Virginia back on, also after an error or Ctrl+C. If the laptop
switches off in the middle, turn Virginia back on with "make recover".
"""

import signal
import subprocess
import sys
import time

import httpx2

SHARED = "https://api.reasonex.barath.fyi"
VIRGINIA = "https://use1.reasonex.barath.fyi"
OREGON = "https://usw2.reasonex.barath.fyi"
SECONDS_BETWEEN_CHECKS = 2
LONGEST_WAIT_SECONDS = 600


def read_admin_key() -> str:
    """Read the key with your own AWS login. Never print it."""
    command = "aws ssm get-parameter --region us-east-1 --name /reasonex/admin-key"
    command += " --with-decryption --query Parameter.Value --output text"
    result = subprocess.run(command.split(), stdout=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise SystemExit("Could not read the admin key. Run 'aws login' first.")
    return result.stdout.strip()


def find_region(address: str) -> str | None:
    """Return the region that answers, or None when we get an error."""
    try:
        # A new connection each time, so we look up the address again.
        response = httpx2.get(f"{address}/health", timeout=5)
        return response.json()["region"] if response.status_code == 200 else None
    except (httpx2.HTTPError, ValueError):
        return None


def break_virginia(key: str, enabled: bool) -> None:
    response = httpx2.post(
        f"{VIRGINIA}/admin/simulate-failure",
        headers={"X-Admin-Key": key},
        json={"enabled": enabled},
        timeout=15,
    )
    response.raise_for_status()


def repair_virginia(key: str) -> None:
    for _ in range(5):
        try:
            break_virginia(key, False)
            print("Virginia is back on.")
            return
        except httpx2.HTTPError as error:
            print(f"Could not turn Virginia back on, trying again: {error}")
            time.sleep(SECONDS_BETWEEN_CHECKS)
    if find_region(VIRGINIA) == "us-east-1":
        raise SystemExit("Virginia works, but it refused our request. See above.")
    raise SystemExit("VIRGINIA IS STILL OFF. Run 'make recover' now.")


def wait_for(region: str) -> tuple[float, int]:
    """Wait until the shared address reaches this region. Return seconds and errors."""
    started = time.monotonic()
    errors = 0
    while time.monotonic() - started < LONGEST_WAIT_SECONDS:
        found = find_region(SHARED)
        if found == region:
            return time.monotonic() - started, errors
        errors += found is None
        time.sleep(SECONDS_BETWEEN_CHECKS)
    raise SystemExit(f"{region} did not answer in {LONGEST_WAIT_SECONDS} seconds.")


def main() -> None:
    key = read_admin_key()
    if sys.argv[1:] == ["recover"]:
        repair_virginia(key)
        return

    # Never break Virginia when Oregon cannot take over.
    regions = [find_region(address) for address in (SHARED, VIRGINIA, OREGON)]
    if regions != ["us-east-1", "us-east-1", "us-west-2"]:
        raise SystemExit(f"Not ready, so nothing was changed. Answers: {regions}")
    if input("Visitors will get errors for a few minutes. Type yes: ") != "yes":
        raise SystemExit("Stopped. Nothing was changed.")

    # Closing the terminal must also turn Virginia back on.
    for name in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(name, signal.default_int_handler)

    try:
        break_virginia(key, True)
        print("Virginia is off. Waiting for Oregon...")
        to_oregon = wait_for("us-west-2")
        print("Oregon answers. Open the web page now to see it.")
    finally:
        repair_virginia(key)
    print("Waiting for Virginia to take over again...")
    to_virginia = wait_for("us-east-1")

    print("\n| Step | Time | Failed checks |\n| --- | --- | --- |")
    print(f"| Virginia fails, Oregon answers | {to_oregon[0]:.0f} s | {to_oregon[1]} |")
    print(
        f"| Virginia is back, and answers | {to_virginia[0]:.0f} s | {to_virginia[1]} |"
    )


if __name__ == "__main__":
    main()
