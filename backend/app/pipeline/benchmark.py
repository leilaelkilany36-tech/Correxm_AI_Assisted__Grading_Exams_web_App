"""Offline metrics for synthetic OCR, question-matching, and grading cases.

Run from the backend directory with:
    python -m app.pipeline.benchmark
"""

import argparse
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Sequence

from app.pipeline.question_matching import QuestionMatcher
from app.pipeline.subquestion_grading import aggregate_subquestion_scores


DEFAULT_DATASET = (
    Path(__file__).resolve().parents[2] / "benchmarks" / "pipeline_cases.json"
)


def edit_distance(reference: Sequence[str], prediction: Sequence[str]) -> int:
    """Return Levenshtein distance using memory proportional to the shorter input."""
    if len(reference) < len(prediction):
        reference, prediction = prediction, reference

    previous_row = list(range(len(prediction) + 1))
    for reference_index, reference_item in enumerate(reference, start=1):
        current_row = [reference_index]
        for prediction_index, prediction_item in enumerate(prediction, start=1):
            current_row.append(
                min(
                    current_row[-1] + 1,
                    previous_row[prediction_index] + 1,
                    previous_row[prediction_index - 1]
                    + (reference_item != prediction_item),
                )
            )
        previous_row = current_row
    return previous_row[-1]


def _require_list(dataset: dict[str, Any], key: str) -> list[dict[str, Any]]:
    cases = dataset.get(key)
    if not isinstance(cases, list) or any(not isinstance(case, dict) for case in cases):
        raise ValueError(f"Dataset field '{key}' must be an array of objects")
    return cases


def _require_text(case: dict[str, Any], field: str) -> str:
    value = case.get(field)
    if not isinstance(value, str):
        raise ValueError(f"Case field '{field}' must be a string")
    return value


def _require_number(case: dict[str, Any], field: str) -> float:
    value = case.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Case field '{field}' must be numeric")
    if not math.isfinite(value):
        raise ValueError(f"Case field '{field}' must be finite")
    return float(value)


def _rate(numerator: int | float, denominator: int | float) -> float:
    return numerator / denominator if denominator else 0.0


def _ocr_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    char_errors = 0
    reference_characters = 0
    word_errors = 0
    reference_words = 0

    for case in cases:
        reference = _require_text(case, "reference")
        prediction = _require_text(case, "prediction")
        char_errors += edit_distance(reference, prediction)
        reference_characters += len(reference)
        reference_tokens = reference.split()
        prediction_tokens = prediction.split()
        word_errors += edit_distance(reference_tokens, prediction_tokens)
        reference_words += len(reference_tokens)

    return {
        "cases": len(cases),
        "character_errors": char_errors,
        "reference_characters": reference_characters,
        "character_error_rate": _rate(char_errors, reference_characters),
        "word_errors": word_errors,
        "reference_words": reference_words,
        "word_error_rate": _rate(word_errors, reference_words),
    }


def _ocr_model_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare candidate OCR model outputs against the same reference texts."""
    totals: dict[str, dict[str, int]] = {}
    expected_models: set[str] | None = None

    for case in cases:
        predictions = case.get("model_predictions")
        if predictions is None:
            continue
        if not isinstance(predictions, dict) or not predictions:
            raise ValueError("OCR 'model_predictions' must be a non-empty object")
        if any(not isinstance(name, str) or not name.strip() for name in predictions):
            raise ValueError("OCR model names must be non-empty strings")
        if any(not isinstance(value, str) for value in predictions.values()):
            raise ValueError("OCR model predictions must be strings")

        model_names = set(predictions)
        if expected_models is None:
            expected_models = model_names
        elif model_names != expected_models:
            raise ValueError(
                "Each OCR model benchmark case must contain predictions for the same models"
            )

        reference = _require_text(case, "reference")
        for model, prediction in predictions.items():
            totals.setdefault(
                model,
                {
                    "cases": 0,
                    "character_errors": 0,
                    "reference_characters": 0,
                    "word_errors": 0,
                    "reference_words": 0,
                },
            )
            metrics = totals[model]
            metrics["cases"] += 1
            metrics["character_errors"] += edit_distance(reference, prediction)
            metrics["reference_characters"] += len(reference)
            reference_words = reference.split()
            metrics["word_errors"] += edit_distance(reference_words, prediction.split())
            metrics["reference_words"] += len(reference_words)

    models = {
        name: {
            **metrics,
            "character_error_rate": _rate(
                metrics["character_errors"], metrics["reference_characters"]
            ),
            "word_error_rate": _rate(
                metrics["word_errors"], metrics["reference_words"]
            ),
        }
        for name, metrics in sorted(totals.items())
    }
    recommended_model = min(
        models,
        key=lambda name: (
            models[name]["character_error_rate"],
            models[name]["word_error_rate"],
            name,
        ),
        default=None,
    )
    return {"models": models, "recommended_model": recommended_model}


def _matching_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    correct = 0
    missed = 0
    incorrect = 0

    for case in cases:
        questions = case.get("exam_questions")
        submission_question = case.get("submission_question")
        if not isinstance(questions, list) or not isinstance(
            submission_question, dict
        ):
            raise ValueError(
                "Matching cases require 'exam_questions' and 'submission_question'"
            )

        exam_questions = []
        expected_ids = set()
        for question in questions:
            if not isinstance(question, dict):
                raise ValueError("Exam questions must be objects")
            question_id = question.get("id")
            number = question.get("question_number")
            text = question.get("text")
            if not all(isinstance(value, str) for value in (question_id, number, text)):
                raise ValueError(
                    "Exam questions require string 'id', 'question_number', and 'text'"
                )
            exam_questions.append(
                SimpleNamespace(
                    id=question_id,
                    question_number=number,
                    text=text,
                )
            )
            expected_ids.add(question_id)

        if len(expected_ids) != len(exam_questions):
            raise ValueError("Exam question IDs must be unique within a case")

        actual_question = QuestionMatcher(exam_questions).match(
            submission_question.get("question_number", ""),
            submission_question.get("question_text", ""),
        )
        actual_id = actual_question.id if actual_question else None
        expected_id = case.get("expected_question_id")
        if expected_id is not None and expected_id not in expected_ids:
            raise ValueError("Expected question ID must exist in the exam questions")

        if actual_id == expected_id:
            correct += 1
        elif actual_id is None:
            missed += 1
        else:
            incorrect += 1

    return {
        "cases": len(cases),
        "correct": correct,
        "match_rate": _rate(correct, len(cases)),
        "missed": missed,
        "incorrect": incorrect,
    }


def _grading_metrics(
    cases: list[dict[str, Any]], tolerance: float
) -> dict[str, Any]:
    absolute_errors = []
    within_tolerance = 0
    out_of_range = 0

    for case in cases:
        expected = _require_number(case, "expected_score")
        predicted = _require_number(case, "predicted_score")
        max_points = _require_number(case, "max_points")
        if max_points < 0:
            raise ValueError("Maximum points must be non-negative")
        absolute_error = abs(predicted - expected)
        absolute_errors.append(absolute_error)
        if absolute_error <= tolerance:
            within_tolerance += 1
        if predicted < 0 or predicted > max_points:
            out_of_range += 1

    return {
        "cases": len(cases),
        "mean_absolute_error": (
            sum(absolute_errors) / len(absolute_errors) if absolute_errors else None
        ),
        "within_tolerance": within_tolerance,
        "within_tolerance_rate": _rate(within_tolerance, len(cases)),
        "out_of_range_predictions": out_of_range,
    }


def _subquestion_metrics(
    cases: list[dict[str, Any]], tolerance: float
) -> dict[str, Any]:
    correct = 0
    absolute_errors = []

    for case in cases:
        scores = case.get("scores")
        expected_count = case.get("expected_count")
        expected_score = case.get("expected_parent_score")
        if not isinstance(scores, list):
            raise ValueError("Subquestion case 'scores' must be an array")
        if isinstance(expected_count, bool) or not isinstance(expected_count, int):
            raise ValueError("Subquestion case 'expected_count' must be an integer")
        if expected_score is not None and (
            isinstance(expected_score, bool)
            or not isinstance(expected_score, (int, float))
            or not math.isfinite(expected_score)
        ):
            raise ValueError("Expected parent score must be finite or null")

        actual_score = aggregate_subquestion_scores(scores, expected_count)
        if actual_score is None and expected_score is None:
            correct += 1
        elif actual_score is not None and expected_score is not None:
            error = abs(actual_score - expected_score)
            absolute_errors.append(error)
            if error <= tolerance:
                correct += 1

    return {
        "cases": len(cases),
        "correct": correct,
        "match_rate": _rate(correct, len(cases)),
        "mean_absolute_error": (
            sum(absolute_errors) / len(absolute_errors) if absolute_errors else None
        ),
    }


def run_benchmark(dataset: dict[str, Any], tolerance: float = 0.01) -> dict[str, Any]:
    """Evaluate offline fixture predictions against their synthetic references."""
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and non-negative")

    ocr_cases = _require_list(dataset, "ocr_cases")
    matching_cases = _require_list(dataset, "matching_cases")
    grading_cases = _require_list(dataset, "grading_cases")
    subquestion_cases = _require_list(dataset, "subquestion_cases")

    return {
        "tolerance": tolerance,
        "ocr": _ocr_metrics(ocr_cases),
        "ocr_model_selection": _ocr_model_metrics(ocr_cases),
        "question_matching": _matching_metrics(matching_cases),
        "grading": _grading_metrics(grading_cases, tolerance),
        "subquestion_grading": _subquestion_metrics(subquestion_cases, tolerance),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute offline metrics and compare OCR models on benchmark cases."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="Path to a JSON benchmark dataset",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=0.01,
        help="Maximum grading score difference counted as within tolerance",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path to save the JSON report",
    )
    args = parser.parse_args()

    with args.dataset.open(encoding="utf-8") as dataset_file:
        dataset = json.load(dataset_file)
    if not isinstance(dataset, dict):
        raise ValueError("Benchmark dataset root must be a JSON object")

    report = run_benchmark(dataset, tolerance=args.tolerance)
    serialized_report = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(serialized_report + "\n", encoding="utf-8")
    print(serialized_report)


if __name__ == "__main__":
    main()
