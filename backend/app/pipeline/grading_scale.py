"""Helpers for keeping question and submission scores within their rubrics."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


_SCORE_QUANTUM = Decimal("0.01")


def clamp_question_score(score: float | None, max_points: float) -> float | None:
    """Round a question score to two decimals and clamp it to its point limit."""
    if score is None:
        return None

    try:
        score_value = Decimal(str(score))
        max_value = Decimal(str(max_points))
    except InvalidOperation as error:
        raise ValueError("Question scores and point limits must be numeric") from error

    if not score_value.is_finite() or not max_value.is_finite() or max_value < 0:
        raise ValueError("Question scores and point limits must be finite and non-negative")

    rounded_score = score_value.quantize(_SCORE_QUANTUM, rounding=ROUND_HALF_UP)
    return float(min(max(rounded_score, Decimal(0)), max_value))


def scale_score_to_total(
    earned_points: float,
    available_points: float,
    target_total: float,
) -> float:
    """Scale earned rubric points to the exam total, without exceeding either limit."""
    try:
        earned = Decimal(str(earned_points))
        available = Decimal(str(available_points))
        target = Decimal(str(target_total))
    except InvalidOperation as error:
        raise ValueError("Score totals and point limits must be numeric") from error

    if not all(value.is_finite() for value in (earned, available, target)):
        raise ValueError("Score totals and point limits must be finite")
    if available <= 0 or target < 0:
        raise ValueError("Available points must be positive and the target total non-negative")

    bounded_earned = min(max(earned, Decimal(0)), available)
    scaled = (bounded_earned * target / available).quantize(
        _SCORE_QUANTUM,
        rounding=ROUND_HALF_UP,
    )
    return float(min(scaled, target))
