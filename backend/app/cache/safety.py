"""Decides whether a question is safe to save and reuse."""

import re

# We only have an English word list, so other languages always skip the cache.
CHECKED_LANGUAGES = {"en"}

TIME_SENSITIVE = re.compile(
    r"""
    \b(
        today('?s)? | tonight | tomorrow | yesterday
      | now | nowadays | current | currently | at\s+the\s+moment
      | latest | newest | recent | recently | upcoming
      | (this|last|next)\s+(hour|morning|afternoon|evening|week|weekend|month|quarter|year)
      | what\s+(time|day|date|year)\s+is\s+it | what('?s|\s+is)\s+the\s+(time|date)
      | news | headlines | weather | forecast | temperature
      | price | prices | pricing | cost | costs | how\s+much\s+(is|are|does|do)
      | stock | stocks | exchange\s+rate | interest\s+rates?
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def is_safe_to_cache(question: str, language: str) -> bool:
    """Return False when the answer may change over time, or when we cannot tell."""
    if language not in CHECKED_LANGUAGES:
        return False
    plain_question = question.replace("\u2019", "'")  # phones type a curly apostrophe
    return TIME_SENSITIVE.search(plain_question) is None