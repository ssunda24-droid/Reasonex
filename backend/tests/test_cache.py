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
        "What is an order 2 polynomial?",  # too short to be an order number
        "What happened between 1914 and 1918?",
        "How do I reverse a list in Python?",
        "Can I use Redis as a database?",
        "What is an I/O error?",
        "What caused World War I?",
        "What's address resolution?",
        "What is open source?",
        "What is the order of operations?",
        "What is the last element of a list?",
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
        "Who won the game last night?",
        "Who won the last election?",
        "What was the score of the Lakers game?",
        "How old is the Prime Minister?",
        "Is it raining in Boston?",
        "Are flights to Boston delayed?",
        "Is the store open?",
        "How many days until Christmas?",
        "exchange-rate USD EUR",
        "Bitcoin value",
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
        "Who owns (555) 123-4567?",
        "Who owns 555.123.4567?",
        "Whose SSN is 123-45-6789?",
        "Where is order 12345?",
        "Who paid invoice #12345?",
        "Who owns account number: 12345?",
        "Who is Asha Patel?",
        "Who is the CEO of Apple?",
        "What's John Smith's salary?",
        "What is John's home address?",
        "Show me the account for John Smith",
        "Reset the password for alice",
        "I live in Boston, which doctor should I see?",
        "I was fired, can I sue?",
        "I\u2019ve got cancer, what can help?",
        "What do you know about me?",
        "Tell me about myself",
    ],
)
def test_personal_questions_skip_the_cache(question):
    assert not is_safe_to_cache(question, "en")


def test_languages_we_cannot_check_skip_the_cache():
    assert not is_safe_to_cache("¿Qué tiempo hace hoy?", "es")
