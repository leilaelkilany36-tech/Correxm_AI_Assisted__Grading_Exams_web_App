import unittest
from unittest.mock import patch

from app.pipeline.structuration import (
    structure_exam_text,
    structure_submission_text,
    validate_structured_exam,
    validate_structured_submission,
)


class StructurationTests(unittest.TestCase):
    def test_validates_exam_sections_and_questions(self):
        result = validate_structured_exam(
            {
                "sections": [
                    {
                        "title": "Partie 1",
                        "type": "written",
                        "questions": [
                            {"question": "Calculez x", "points": 2}
                        ],
                    }
                ]
            }
        )
        self.assertEqual(result["sections"][0]["questions"][0]["points"], 2)

    def test_rejects_exam_without_question_text(self):
        with self.assertRaises(ValueError):
            validate_structured_exam(
                {"sections": [{"title": "Partie", "questions": [{}]}]}
            )

    def test_validates_submission_question_number(self):
        result = validate_structured_submission(
            {
                "sections": [
                    {
                        "title": "Partie",
                        "questions": [
                            {
                                "questionNumber": "1.a",
                                "studentAnswer": "Réponse",
                                "isAnswered": True,
                            }
                        ],
                    }
                ]
            }
        )
        self.assertEqual(
            result["sections"][0]["questions"][0]["questionNumber"],
            "1.a",
        )

    def test_rejects_submission_without_question_number(self):
        with self.assertRaises(ValueError):
            validate_structured_submission(
                {"sections": [{"title": "Partie", "questions": [{}]}]}
            )

    def test_structure_exam_text_uses_shared_client(self):
        with patch(
            "app.pipeline.structuration.GroqLlmClient"
        ) as client_class:
            client_class.return_value.structure_json.return_value = {
                "sections": [
                    {
                        "title": "Exercice",
                        "questions": [
                            {"question": "Démontrer le résultat", "points": 3}
                        ],
                    }
                ]
            }
            result = structure_exam_text(
                "Exercice: Démontrer le résultat",
                {"type": "object"},
            )
        self.assertEqual(result["sections"][0]["questions"][0]["points"], 3)

    def test_structure_submission_text_rejects_missing_numbers(self):
        with patch(
            "app.pipeline.structuration.GroqLlmClient"
        ) as client_class:
            client_class.return_value.structure_json.return_value = {
                "sections": [{"title": "Partie", "questions": [{}]}]
            }
            with self.assertRaises(ValueError):
                structure_submission_text(
                    "Une réponse sans numéro",
                    {"type": "object"},
                )


if __name__ == "__main__":
    unittest.main()
