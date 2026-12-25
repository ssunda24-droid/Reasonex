"""Decides whether a question is safe to save and reuse."""

import re

# We only have English word lists, so other languages always skip the cache.
CHECKED_LANGUAGES = {"en"}

# Words that mean the answer may change over time.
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

# Signs that the question is about one person or their private data.
PERSONAL = re.compile(
    r"""
      \b(my | mine | our | ours)\b                 # my account, our order
    | \b(i'm | i\s+am | am\s+i)\b                  # I am 40 and have diabetes
    | \b(i\s+have | (do|did)\s+i\s+(have|owe))\b   # how many leave days do I have
    | \S+@\S+                                      # an email address
    | \d{6,}                                       # an account or order number
    | \d{3}[-\s]\d{3}[-\s]\d{4}                    # a phone number
    """,
    re.IGNORECASE | re.VERBOSE,
)


def is_safe_to_cache(question: str, language: str) -> bool:
    """Return False if the answer may change, is personal, or we cannot tell."""
    # We cannot check this language, so do not risk saving the answer.
    if language not in CHECKED_LANGUAGES:
        return False

    # Phones type a curly apostrophe, so change it to a normal one first.
    plain_question = question.replace("\u2019", "'")

    # Safe only when neither list finds a match.
    return not (
        TIME_SENSITIVE.search(plain_question) or PERSONAL.search(plain_question)
    )
