"""The failover test breaks the live app, so it must always repair it."""

import runpy
from pathlib import Path

import httpx2
import pytest

SCRIPT = Path(__file__).parents[2] / "benchmarks" / "failover.py"


class FakeAws:
    """Two regions, and a shared address that follows Virginia's switch."""

    def __init__(self):
        self.broken = False
        self.switched = []
        self.oregon_works = True
        self.moves = True

    def get(self, url, timeout):
        if "usw2." in url or ("api." in url and self.broken and self.moves):
            status, region = 200 if self.oregon_works else 503, "us-west-2"
        else:
            status, region = 503 if self.broken else 200, "us-east-1"
        return httpx2.Response(status, json={"region": region})

    def post(self, url, headers, json, timeout):
        assert "use1." in url  # never the shared address
        self.broken = json["enabled"]
        self.switched.append(self.broken)
        return httpx2.Response(200, request=httpx2.Request("POST", url))


@pytest.fixture
def aws(monkeypatch):
    fake = FakeAws()
    monkeypatch.setattr(httpx2, "get", fake.get)
    monkeypatch.setattr(httpx2, "post", fake.post)
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    monkeypatch.setattr("sys.argv", ["failover.py"])
    monkeypatch.setattr("signal.signal", lambda *_: None)
    return fake


def run():
    script = runpy.run_path(str(SCRIPT))
    values = script["main"].__globals__
    values["read_admin_key"] = lambda: "test-key"
    values["SECONDS_BETWEEN_CHECKS"] = 0
    values["LONGEST_WAIT_SECONDS"] = 0.05
    script["main"]()


def test_measures_both_moves(aws, monkeypatch, capsys):
    run()
    assert aws.switched == [True, False]
    output = capsys.readouterr().out
    assert "Oregon answers | 0 s | 0 |" in output
    assert "test-key" not in output


def test_repairs_virginia_when_oregon_never_answers(aws, monkeypatch):
    aws.moves = False
    with pytest.raises(SystemExit, match="us-west-2 did not answer"):
        run()
    assert aws.switched == [True, False]


def test_repairs_virginia_after_ctrl_c(aws, monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    aws.moves = False
    monkeypatch.setattr("time.sleep", stop)
    with pytest.raises(KeyboardInterrupt):
        run()
    assert aws.switched == [True, False]


def test_changes_nothing_when_oregon_is_down(aws, monkeypatch):
    aws.oregon_works = False
    with pytest.raises(SystemExit, match="Not ready"):
        run()
    assert aws.switched == []


def test_changes_nothing_without_a_yes(aws, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "no")
    with pytest.raises(SystemExit, match="Nothing was changed"):
        run()
    assert aws.switched == []


def test_recover_only_repairs(aws, monkeypatch):
    monkeypatch.setattr("sys.argv", ["failover.py", "recover"])
    run()
    assert aws.switched == [False]


@pytest.mark.parametrize(
    "broken, message", [(True, "STILL OFF"), (False, "Virginia works")]
)
def test_says_if_virginia_is_really_off(aws, monkeypatch, broken, message):
    def refuse(url, **_):
        return httpx2.Response(401, request=httpx2.Request("POST", url))

    aws.broken = broken
    monkeypatch.setattr(httpx2, "post", refuse)
    monkeypatch.setattr("sys.argv", ["failover.py", "recover"])
    with pytest.raises(SystemExit, match=message):
        run()
