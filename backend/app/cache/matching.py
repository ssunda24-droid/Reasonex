"""Gives every question a fixed ID, so the same question is saved only once."""

import hashlib
import json

from app.contracts.schemas import CacheScope


def make_hash(*parts: str) -> str:
    """Turn some text into a short, fixed code. Same text in, same code out."""
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def make_cache_id(scope: CacheScope, question: str) -> str:
    """Return the ID for this question, AI model and language."""
    # Extra spaces do not change a question, so "What  is RAG?" gets the same ID.
    clean_question = " ".join(question.split())
    return make_hash(scope.ai_model, scope.language, clean_question)
