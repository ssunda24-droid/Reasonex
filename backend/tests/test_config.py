import pytest
from pydantic import ValidationError

from app.core.config import Settings


def make_settings(**values) -> Settings:
    # _env_file=None ignores the real .env, so the test is the same on every laptop.
    return Settings(_env_file=None, **values)


def test_environment_variables_replace_the_defaults(monkeypatch):
    monkeypatch.setenv("TEXT_MODEL_ID", "model-1")
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    settings = make_settings()
    assert settings.text_model_id == "model-1"
    assert settings.aws_region == "us-west-2"


def test_missing_text_model_is_rejected(monkeypatch):
    monkeypatch.delenv("TEXT_MODEL_ID", raising=False)
    with pytest.raises(ValidationError):
        make_settings()


def test_threshold_above_one_is_rejected():
    with pytest.raises(ValidationError):
        make_settings(text_model_id="model-1", similarity_threshold=1.5)