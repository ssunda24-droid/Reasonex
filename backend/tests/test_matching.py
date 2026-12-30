import pytest

from app.cache.matching import has_different_meaning


@pytest.mark.parametrize(
    ("question", "saved_question"),
    [
        # The two sides changed places.
        (
            "How do I copy a file from EC2 to S3?",
            "How do I copy a file from S3 to EC2?",
        ),
        ("Formula for Fahrenheit to Celsius?", "Formula for Celsius to Fahrenheit?"),
        ("Translate French into English", "Translate English to French"),
        (
            "How do I get from Boston to New York?",
            "How do I get from New York to Boston?",
        ),
        ("Is Java faster than Python?", "Is Python faster than Java?"),
        # Opposite words.
        ("What are the cons of RAG?", "What are the pros of RAG?"),
        ("What are the drawbacks of RAG?", "What are the advantages of RAG?"),
        ("How do I stop a server?", "How do I start a server?"),
        ("How do I disable SSH?", "How do I enable SSH?"),
        # Only one of them is negative.
        ("Why should you not use RAG?", "Why should you use RAG?"),
        ("Why shouldn’t you use RAG?", "Why should you use RAG?"),
        ("How do I turn off the firewall?", "How do I turn on the firewall?"),
    ],
)
def test_similar_questions_with_different_answers(question, saved_question):
    assert has_different_meaning(question, saved_question)
    assert has_different_meaning(saved_question, question)  # the order must not matter


@pytest.mark.parametrize(
    ("question", "saved_question"),
    [
        ("Can you explain RAG?", "What is RAG?"),
        ("Is raw salmon safe to eat?", "Is it safe to eat raw salmon?"),
        (
            "What is the way to reverse a Python list?",
            "How do I reverse a list in Python?",
        ),
        ("How can I change Celsius into Fahrenheit?", "Convert Celsius to Fahrenheit"),
        (
            "How do I convert to Fahrenheit from Celsius?",
            "Convert Celsius to Fahrenheit",
        ),
        ("What are the benefits of RAG?", "What are the advantages of RAG?"),
        ("Explain the pros and cons of RAG", "What are the pros and cons of RAG?"),
        ("Why doesn't my-app start?", "Why does my-app not start?"),
                # "a" is on both sides of "to", but nothing was swapped.
        (
            "How can I connect a Lambda function to a VPC?",
            "How do I connect a Lambda function to a VPC?",
        ),
    ],
)
def test_same_meaning_can_share_an_answer(question, saved_question):
    assert not has_different_meaning(question, saved_question)
    assert not has_different_meaning(saved_question, question)
