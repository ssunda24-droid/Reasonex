"""Estimates what AI calls cost, in US dollars."""

from app.core.config import Settings


def embedding_cost(settings: Settings, tokens: int) -> float:
    """What one embedding costs. Prices are per one million tokens."""
    return tokens * settings.embedding_price / 1_000_000


def llm_cost(settings: Settings, input_tokens: int, output_tokens: int) -> float:
    """What one LLM answer costs. Reading is cheaper than writing."""
    return (
        input_tokens * settings.text_input_price
        + output_tokens * settings.text_output_price
    ) / 1_000_000


def guess_llm_cost(settings: Settings, question: str, answer: str) -> float:
    """What the LLM would have cost, for an answer that came from the cache."""
    # We do not save token counts, so guess: one token is about 4 English letters.
    return llm_cost(settings, len(question) // 4, len(answer) // 4)
