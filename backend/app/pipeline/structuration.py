"""Text-to-JSON structuring for exam subjects and student submissions."""

from typing import Any

from app.pipeline.llm_client import GroqLlmClient


def validate_structured_exam(value: Any) -> dict[str, Any]:
    """Validate the minimal structure required to persist an exam subject."""
    if not isinstance(value, dict):
        raise ValueError("Structured exam output must be a JSON object")
    sections = value.get("sections")
    if not isinstance(sections, list):
        raise ValueError("Structured exam output must contain a 'sections' array")
    for section in sections:
        if not isinstance(section, dict):
            raise ValueError("Each exam section must be a JSON object")
        if not isinstance(section.get("title"), str):
            raise ValueError("Each exam section must have a title")
        questions = section.get("questions")
        if not isinstance(questions, list):
            raise ValueError("Each exam section must contain a 'questions' array")
        for question in questions:
            if not isinstance(question, dict):
                raise ValueError("Each exam question must be a JSON object")
            if not isinstance(question.get("question") or question.get("questionText"), str):
                raise ValueError("Each exam question must contain question text")
    return value


def validate_structured_submission(value: Any) -> dict[str, Any]:
    """Validate the minimum structure consumed by submission grading."""
    if not isinstance(value, dict):
        raise ValueError("Structured submission output must be a JSON object")
    sections = value.get("sections")
    if not isinstance(sections, list):
        raise ValueError("Structured submission output must contain a 'sections' array")
    for section in sections:
        if not isinstance(section, dict):
            raise ValueError("Each submission section must be a JSON object")
        questions = section.get("questions")
        if not isinstance(questions, list):
            raise ValueError("Each submission section must contain a 'questions' array")
        for question in questions:
            if not isinstance(question, dict):
                raise ValueError("Each submission question must be a JSON object")
            if "questionNumber" not in question:
                raise ValueError("Each submission question must contain 'questionNumber'")
    return value


def structure_exam_text(text: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Convert extracted exam text into validated structured JSON."""
    client = GroqLlmClient()
    value = client.structure_json(
        text,
        schema,
        instructions=(
            "Extract every section, question, sub-question, point value, "
            "and explicitly marked MCQ answer key. Do not invent any answer "
            "unless it is written in the source."
        ),
    )
    return validate_structured_exam(value)


def structure_submission_text(
    text: str,
    schema: dict[str, Any],
) -> dict[str, Any]:
    """Convert extracted student-answer text into validated submission JSON."""
    client = GroqLlmClient()
    value = client.structure_json(
        text,
        schema,
        instructions=(
            "Extract all student answers and nested sub-questions. Preserve "
            "question numbers exactly and set isAnswered true only when an answer "
            "is visible."
        ),
    )
    return validate_structured_submission(value)
