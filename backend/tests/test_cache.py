import pytest

from app.cache.safety import is_safe_to_cache


@pytest.mark.parametrize(
    "question",
    [
        "What is RAG?",
        "Can you explain RAG?",
        "How do I reset my password?",
        "How do I know if my code works?",  # "know" contains "now"
        "How do snowflakes form?",  # "snowflakes" contains "now"
    ],
)
def test_general_questions_are_safe_to_cache(question):
    assert is_safe_to_cache(question, "en")


@pytest.mark.parametrize(
    "question",
    [
        "What happened today?",
        "What's today\u2019s date?",
        "WHAT IS THE WEATHER IN PARIS?",
        "Who is the president now?",
        "What is the latest iPhone?",
        "What are gold prices?",
        "How much does a Tesla cost?",
        "What time is it?",
        "Who won the match last week?",
    ],
)
def test_time_sensitive_questions_skip_the_cache(question):
    assert not is_safe_to_cache(question, "en")


def test_languages_we_cannot_check_skip_the_cache():
    assert not is_safe_to_cache("¿Qué tiempo hace hoy?", "es")