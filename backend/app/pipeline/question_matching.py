"""Conservative matching of OCR-read questions to exam questions."""

import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from typing import Any


def normalize_question_number(value: object) -> tuple[str, ...]:
    """Normalize OCR variants while preserving numeric hierarchy."""
    normalized = unicodedata.normalize("NFKC", str(value or "")).casefold().strip()
    normalized = re.sub(
        r"^(?:question\b|quest\b|q(?=[\s.#:-]*\d))[\s.#:-]*",
        "",
        normalized,
    )
    return tuple(
        re.findall(r"\d+|[^\W\d_]+", normalized, flags=re.UNICODE)
    )


def normalize_question_text(value: object) -> str:
    """Normalize casing, accents, and punctuation for exact text fallback."""
    normalized = unicodedata.normalize("NFKD", str(value or "")).casefold()
    normalized = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return " ".join(re.findall(r"[^\W_]+", normalized, flags=re.UNICODE))


class QuestionMatcher:
    """Match by normalized number first, then unique normalized question text."""

    def __init__(self, questions: Iterable[Any]):
        self._by_number = defaultdict(list)
        self._by_text = defaultdict(list)
        for question in questions:
            number = normalize_question_number(question.question_number)
            text = normalize_question_text(question.text)
            if number:
                self._by_number[number].append(question)
            if text:
                self._by_text[text].append(question)

    def match(
        self,
        question_number: object,
        question_text: object = None,
        parent_question_number: object = None,
    ) -> Any | None:
        number = normalize_question_number(question_number)
        number_matches = self._by_number.get(number, [])
        if parent_question_number is not None:
            parent_number = normalize_question_number(parent_question_number)
            if (
                parent_number
                and number
                and number[: len(parent_number)] != parent_number
            ):
                contextual_number = parent_number + number
                contextual_matches = self._by_number.get(contextual_number, [])
                if len(contextual_matches) == 1:
                    number_matches = contextual_matches
        text = normalize_question_text(question_text)
        text_matches = self._by_text.get(text, []) if text else []

        number_match = number_matches[0] if len(number_matches) == 1 else None
        text_match = text_matches[0] if len(text_matches) == 1 else None

        if number_match is not None and text_match is not None:
            return number_match if number_match is text_match else None
        if number_match is not None:
            return number_match
        return text_match
