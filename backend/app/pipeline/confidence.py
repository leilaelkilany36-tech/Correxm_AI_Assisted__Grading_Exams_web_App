"""Conservative confidence and review-threshold helpers."""

import os
import re
import unicodedata
from typing import Iterable


def normalize_text(value: object) -> str:
    text = unicodedata.normalize("NFKC", str(value or "").casefold())
    text = "".join(
        character
        for character in text
        if not unicodedata.combining(character)
    )
    return " ".join(re.findall(r"[^\W_]+", text, flags=re.UNICODE))


def levenshtein_distance(reference: object, prediction: object) -> int:
    reference_tokens = str(reference or "").split()
    prediction_tokens = str(prediction or "").split()
    if len(reference_tokens) < len(prediction_tokens):
        reference_tokens, prediction_tokens = prediction_tokens, reference_tokens

    previous = list(range(len(prediction_tokens) + 1))
    for reference_index, reference_token in enumerate(reference_tokens, start=1):
        current = [reference_index]
        for prediction_index, prediction_token in enumerate(prediction_tokens, start=1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[prediction_index] + 1,
                    previous[prediction_index - 1]
                    + (reference_token != prediction_token),
                )
            )
        previous = current
    return previous[-1]


def text_similarity(reference: object, prediction: object) -> float:
    reference_text = normalize_text(reference)
    prediction_text = normalize_text(prediction)
    if not reference_text and not prediction_text:
        return 1.0
    if not reference_text or not prediction_text:
        return 0.0
    distance = levenshtein_distance(reference_text, prediction_text)
    maximum_token_count = max(
        len(reference_text.split()),
        len(prediction_text.split()),
    )
    return max(0.0, 1.0 - distance / maximum_token_count)


def confidence_threshold(default: float = 0.75) -> float:
    raw_value = os.getenv("CONFIDENCE_THRESHOLD")
    if raw_value is None:
        return default
    try:
        threshold = float(raw_value)
    except ValueError:
        return default
    return min(1.0, max(0.0, threshold))


def combined_confidence(
    *,
    ocr_similarity: float,
    structured_question_count: int,
    matched_question_count: int,
    grading_passes_consistent: bool,
) -> float:
    valid_ocr_similarity = min(1.0, max(0.0, float(ocr_similarity)))
    if structured_question_count > 0:
        matching_score = matched_question_count / structured_question_count
    else:
        matching_score = 0.0
    matching_score = min(1.0, max(0.0, matching_score))
    grading_score = 1.0 if grading_passes_consistent else 0.0
    return round(
        valid_ocr_similarity * 0.50
        + matching_score * 0.35
        + grading_score * 0.15,
        4,
    )


def should_require_review(
    confidence: float,
    *,
    threshold: float | None = None,
) -> bool:
    review_threshold = confidence_threshold() if threshold is None else threshold
    return confidence < min(1.0, max(0.0, review_threshold))


def average_similarity(readings: Iterable[object]) -> float:
    values = [str(value or "") for value in readings]
    if len(values) < 2:
        return 1.0
    similarities = [
        text_similarity(values[index - 1], values[index])
        for index in range(1, len(values))
    ]
    return sum(similarities) / len(similarities)
