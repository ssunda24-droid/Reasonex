"""Measures how often the cache reuses the right answer, and the wrong one.

It uses the real Titan model, but not Valkey or the text model, so it is cheap and
does not change any saved answers. Run it from the backend folder:

    PYTHONPATH=. uv run python ../benchmarks/accuracy.py
"""

import json
import math
from pathlib import Path

from app.cache.matching import has_different_meaning
from app.cache.safety import is_safe_to_cache
from app.core.config import get_settings
from app.inference.bedrock import create_bedrock_client
from app.inference.embeddings import BedrockEmbedder

QUESTIONS_FILE = Path(__file__).parent / "datasets" / "questions.json"
OTHER_THRESHOLDS = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]  # to compare with ours


def get_similarity(first: list[float], second: list[float]) -> float:
    """Cosine similarity, the same measure Valkey uses. 1 = same meaning."""
    return math.sumprod(first, second) / (math.hypot(*first) * math.hypot(*second))


def count_results(
    tests: list[dict], threshold: float, use_checks: bool = True
) -> dict[str, int]:
    """Count what the cache would do with this threshold."""
    counts = {"right hit": 0, "wrong hit": 0, "right miss": 0, "missed hit": 0}
    for test in tests:
        counts[get_result(test, threshold, use_checks)] += 1
    return counts


def get_result(test: dict, threshold: float, use_checks: bool = True) -> str:
    """Compare what the cache would do with what it should do."""
    blocked = use_checks and has_different_meaning(test["question"], test["closest"])
    if test["score"] >= threshold and not blocked:  # the cache would reuse the answer
        return "right hit" if test["closest"] == test["expected"] else "wrong hit"
    return "right miss" if test["expected"] is None else "missed hit"


def main() -> None:
    settings = get_settings()
    client = create_bedrock_client(settings.aws_region)
    embedder = BedrockEmbedder(
        client, settings.embedding_model_id, settings.embedding_dimensions
    )
    groups = json.loads(QUESTIONS_FILE.read_text())

    # Pretend these questions are already in the cache.
    saved = {group["saved"]: embedder.embed(group["saved"]).vector for group in groups}

    # Ask each test question, and find the closest saved one, as Valkey does.
    tests = []
    for group in groups:
        # "expected" is the saved question it should match. None means no match.
        questions = [(question, group["saved"]) for question in group["same"]]
        questions += [(question, None) for question in group["different"]]
        for question, expected in questions:
            if not is_safe_to_cache(question, settings.answer_language):
                raise SystemExit(
                    f"This question skips the cache, change it: {question}"
                )
            embedding = embedder.embed(question).vector
            score, closest = max(
                (get_similarity(embedding, other), name)
                for name, other in saved.items()
            )
            tests.append(
                {
                    "question": question,
                    "expected": expected,
                    "closest": closest,
                    "score": score,
                }
            )

    same = sum(test["expected"] is not None for test in tests)
    print(f"{len(saved)} saved questions, {len(tests)} test questions")
    print(f"{same} should be a hit, {len(tests) - same} should be a miss\n")

    # One row for each threshold. The star marks the one our app uses.
    ours = settings.similarity_threshold
    print(
        "| Threshold | Right hits | Wrong hits | Wrong hits without our checks | Missed hits |"
    )
    print("| --- | --- | --- | --- | --- |")
    for threshold in sorted({*OTHER_THRESHOLDS, ours}):
        counts = count_results(tests, threshold)
        unchecked = count_results(tests, threshold, use_checks=False)
        star = "*" if threshold == ours else ""
        print(
            f"| {threshold:.2f}{star} | {counts['right hit']} of {same} "
            f"| {counts['wrong hit']} | {unchecked['wrong hit']} "
            f"| {counts['missed hit']} |"
        )

    # List the mistakes, so we can see what kind of question goes wrong.
    for result in ("wrong hit", "missed hit"):
        print(f"\n{result.capitalize()}s at {ours:.2f}:")
        for test in sorted(tests, key=lambda test: -test["score"]):
            if get_result(test, ours) == result:
                print(
                    f"  {test['score']:.3f}  {test['question']}  ->  {test['closest']}"
                )


if __name__ == "__main__":
    main()
