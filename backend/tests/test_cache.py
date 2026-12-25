import pytest

from app.cache.safety import is_safe_to_cache


# General questions have the same answer for everyone, so we can save them.
@pytest.mark.parametrize(
    "question",
    [
        "What is RAG?",
        "Can you explain RAG?",
        "Explain RAG to me",
        "How do I know if code works?",  # "know" contains "now"
        "How do snowflakes form?",  # "snowflakes" contains "now"
    ],
)
def test_general_questions_are_safe_to_cache(question):
    assert is_safe_to_cache(question, "en")


# These answers change over time, so a saved one could be wrong later.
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


# Everyone shares one cache, so private questions must never be saved.
@pytest.mark.parametrize(
    "question",
    [
        "What is in my account?",
        "Where is MY order?",
        "I\u2019m 40 with diabetes, what should I eat?",
        "How many leave days do I have?",
        "Who is asha@example.com?",
        "Where is order 12345678?",
        "Who owns 555-123-4567?",
    ],
)
def test_personal_questions_skip_the_cache(question):
    assert not is_safe_to_cache(question, "en")


def test_languages_we_cannot_check_skip_the_cache():
    assert not is_safe_to_cache("¿Qué tiempo hace hoy?", "es")
