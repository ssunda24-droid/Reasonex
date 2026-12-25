"""Decides whether a question is safe to save and reuse."""

# shortcut: a word list cannot catch every private or changing question, such as
# "Where does John Smith live?". Use a name detector or an AI check before real users.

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
      | (this|last|next)\s+(night|season|game|match|election)
      | (days|weeks|months|long)\s+(until|till) | how\s+old\s+(is|are)
      | (score|result)s?\s+(of|for|in|from)\s.*(game|match|election)
      | (is|are)\s.*(open(?!\s+source)|closed|delayed|cancell?ed)
      | raining | snowing | sunny
      | what\s+(time|day|date|year)\s+is\s+it | what('?s|\s+is)\s+the\s+(time|date)
      | news | headlines | weather | forecast | temperature
      | price | prices | pricing | cost | costs | how\s+much\s+(is|are|does|do)
      | stock | stocks | exchange[-\s]+rates? | interest\s+rates?
      | (bitcoin|crypto|currency|share)\s+value
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Signs that the question is about one person or their private data.
PERSONAL = re.compile(
    r"""
      \b(my | mine | myself | our | ours)\b        # my account, our order
    | \babout\s+me\b
    | \bam\s+i\b
    # "I" as a statement, such as "I live in Boston" or "I'm 40". General questions,
    # such as "How do I...", are allowed. "World War I" and "I/O" are not a person.
    | (?<!\bdo\s)(?<!\bcan\s)(?<!\bshould\s)(?<!\bcould\s)(?<!\bwould\s)
      (?<!\bmust\s)(?<!\bwar\s)\bi\b(?!/|\.e)
    | \bwho('s | \s+is | \s+are)\b                # who is Asha Patel, who is the CEO
    # John's home address. "What's address resolution" is not about a person.
    | \b(?!(what|that|it|here|there|where|how)'s)\w+'s\s+(\w+\s+)?
      (account|address|age|balance|birthday|email|order|password|phone|salary)\b
    # the account for John Smith, the password for alice
    | \b(account|address|balance|email|password|phone|salary)
      \s+(for|of|belonging\s+to)\s+(?!(a|an|the)\b)
    | \b(do|did)\s+i\s+(have|owe)\b              # how many leave days do I have
    | \S+@\S+                                      # an email address
    | \d{6,}                                       # an account or order number
    | \(?\d{3}\)?[-.\s]*\d{3}[-.\s]\d{4}\b         # a phone number
    | \b\d{3}[-\s]\d{2}[-\s]\d{4}\b                # a US social security number
    # order 12345, account number: 12345, invoice #12345
    | \b(order|account|invoice|ticket|case)\s*(number|no\.?|id)?\s*[:\#]?\s*\d{4,}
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
