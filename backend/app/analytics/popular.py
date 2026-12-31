"""The questions that the web page may show as "Most asked"."""

from app.cache.matching import make_cache_id
from app.contracts.schemas import CacheScope
from app.core.config import Settings

# The page is public, and our safety rules miss some private questions. So only
# these can appear. Visitors decide the order, not the words.
APPROVED_QUESTIONS = [
    "What is RAG?",
    "What is a semantic cache?",
    "What is a load balancer?",
    "What is DNS?",
    "What is Docker?",
    "What is an API?",
    "What is supervised learning?",
    "What is a SQL inner join?",
    "What is the difference between TCP and UDP?",
    "What are the advantages of microservices?",
    "What does HTTP status code 404 mean?",
    "How do I create a Git branch?",
    "How do I start an EC2 instance?",
    "How does photosynthesis work?",
    "How do I boil an egg?",
]


def get_approved_questions(settings: Settings) -> dict[str, str]:
    """Return each approved question under the ID that its saved answer has."""
    scope = CacheScope(
        ai_model=settings.text_model_id, language=settings.answer_language
    )
    return {make_cache_id(scope, question): question for question in APPROVED_QUESTIONS}
