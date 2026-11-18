"""Scoring helpers for questions split into independently graded subquestions."""

from collections.abc import Sequence


def aggregate_subquestion_scores(
    scores: Sequence[float | None], expected_count: int
) -> float | None:
    """Return a parent score only when every expected subquestion has a score."""
    if expected_count <= 0 or len(scores) != expected_count:
        return None
    if any(score is None for score in scores):
        return None
    return sum(score for score in scores if score is not None)
