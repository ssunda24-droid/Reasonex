"""Gives every question a fixed ID, and checks that two similar questions really match."""

import hashlib
import json
import re

from app.contracts.schemas import CacheScope

# Similarity cannot see these differences, because the topic is still the same.
# shortcut: this list cannot hold every opposite. Ask a small AI model to compare
# the two questions if wrong answers still get through.
OPPOSITES = [
    ({"advantage", "benefit", "pro", "strength"},
     {"disadvantage", "drawback", "con", "weaknes", "weaknesse"}),
    ({"start", "begin", "launch"}, {"stop", "end", "finish"}),
    ({"enable", "activate"}, {"disable", "deactivate"}),
    ({"encrypt", "encode"}, {"decrypt", "decode"}),
    ({"increase", "raise"}, {"decrease", "reduce", "lower"}),
    ({"create", "add"}, {"delete", "remove"}),
    ({"install"}, {"uninstall"}),
    ({"import", "upload"}, {"export", "download"}),
    ({"open"}, {"close"}),
    ({"allow"}, {"block", "deny"}),
    ({"buy"}, {"sell"}),
    ({"high", "higher"}, {"low", "lower"}),
    ({"highest", "largest", "biggest", "maximum"}, {"lowest", "smallest", "minimum"}),
    ({"before"}, {"after"}),
]  # fmt: skip

# Words that turn a question around: "Why should I use X?" and "Why should I not use X?"
NEGATIVE = re.compile(r"\b(not|cannot|never|without|off|\w+n't)\b")

# The words on each side of these are not the same if we swap them.
DIRECTION_WORDS = {"to", "into", "than"}

# These can be on both sides of "to" without anything being swapped.
SMALL_WORDS = {"a", "an", "the"}

def get_words(question: str) -> list[str]:
    """Split into small-letter words. Drop the last "s", so "pros" matches "pro"."""
    words = re.findall(r"[\w+#]+", question.lower())
    return [word.removesuffix("s") for word in words]


def has_different_meaning(question: str, saved_question: str) -> bool:
    """Return True if two similar questions still need different answers."""
    return (
        _is_negative(question) != _is_negative(saved_question)
        or _has_opposite_words(question, saved_question)
        or _is_swapped(question, saved_question)
    )


def _is_negative(question: str) -> bool:
    # Phones type a curly apostrophe, so change it to a normal one first.
    return bool(NEGATIVE.search(question.lower().replace("\u2019", "'")))


def _has_opposite_words(question: str, saved_question: str) -> bool:
    """One question says "start" and the other says "stop"."""
    first, second = set(get_words(question)), set(get_words(saved_question))
    # Ignore words that are in both, such as "What are the pros and cons?"
    only_first, only_second = first - second, second - first
    return any(
        (only_first & left and only_second & right)
        or (only_first & right and only_second & left)
        for left, right in OPPOSITES
    )


def _is_swapped(question: str, saved_question: str) -> bool:
    """One question says "S3 to EC2" and the other says "EC2 to S3"."""
    before, after = _split_at_direction(question)
    saved_before, saved_after = _split_at_direction(saved_question)
    # Two things must change places. If only one moved, it is just new wording.
    return bool(before & saved_after and after & saved_before)


def _split_at_direction(question: str) -> tuple[set[str], set[str]]:
    """Return the words before and after the last direction word."""
        # Leave out small words, so "a file to a server" does not look swapped.
    words = [word for word in get_words(question) if word not in SMALL_WORDS]
    places = [i for i, word in enumerate(words) if word in DIRECTION_WORDS]
    if not places:
        return set(), set()
    return set(words[: places[-1]]), set(words[places[-1] + 1 :])


def make_hash(*parts: str) -> str:
    """Turn some text into a short, fixed code. Same text in, same code out."""
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def make_cache_id(scope: CacheScope, question: str) -> str:
    """Return the ID for this question, AI model and language."""
    # Extra spaces do not change a question, so "What  is RAG?" gets the same ID.
    clean_question = " ".join(question.split())
    return make_hash(scope.ai_model, scope.language, clean_question)
