"""Shared test fixtures."""

import pytest

from app.contracts.schemas import FailureSwitchState
from app.main import app


class FakeFailureSwitch:
    def __init__(self, region="us-east-1"):
        self.region = region
        self.enabled = False

    def is_enabled(self) -> bool:
        return self.enabled

    def set_enabled(self, enabled: bool) -> FailureSwitchState:
        self.enabled = enabled

        return FailureSwitchState(
            region=self.region,
            enabled=self.enabled,
        )


@pytest.fixture(autouse=True)
def fake_failure_switch(monkeypatch):
    switch = FakeFailureSwitch()

    monkeypatch.setattr(
        app.state,
        "failure_switch",
        switch,
        raising=False,
    )

    return switch