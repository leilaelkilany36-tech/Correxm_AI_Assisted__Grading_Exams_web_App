import unittest

from app.pipeline.grading_engine import GradingEngine


class FakeLlm:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def chat_json(self, messages, temperature=0):
        response = self.responses[min(self.calls, len(self.responses) - 1)]
        self.calls += 1
        return response


class GradingEngineTests(unittest.TestCase):
    def test_median_is_clamped_by_professor_maximum(self):
        engine = GradingEngine(
            passes=3,
            llm_client=FakeLlm(
                [
                    {"earned": 1.5, "feedback": "Partiel"},
                    {"earned": 2.0, "feedback": "Partiel"},
                    {"earned": 99, "feedback": "Invalide"},
                ]
            ),
        )

        score, feedback, needs_review = engine.grade_written_answer(
            question_text="Démontrer",
            student_answer="Réponse",
            max_points=2,
            expected_answer="Démonstration attendue",
            grading_criteria=None,
        )

        self.assertEqual(score, 1.75)
        self.assertTrue(needs_review)
        self.assertIn("Partiel", feedback)

    def test_consistent_passes_return_unclamped_median(self):
        engine = GradingEngine(
            passes=3,
            llm_client=FakeLlm(
                [
                    {"earned": 1.0, "feedback": "Correct"},
                    {"earned": 1.2, "feedback": "Correct"},
                    {"earned": 1.1, "feedback": "Correct"},
                ]
            ),
        )

        score, feedback, needs_review = engine.grade_written_answer(
            question_text="Question",
            student_answer="Réponse",
            max_points=3,
            expected_answer=None,
            grading_criteria="Barème du professeur",
        )

        self.assertEqual(score, 1.1)
        self.assertFalse(needs_review)
        self.assertEqual(feedback, "Correct")

    def test_no_valid_pass_returns_unavailable_score(self):
        engine = GradingEngine(
            passes=2,
            llm_client=FakeLlm([{"score": 2, "feedback": "Ancien format"}]),
        )

        score, feedback, needs_review = engine.grade_written_answer(
            question_text="Question",
            student_answer="Réponse",
            max_points=2,
            expected_answer=None,
            grading_criteria=None,
        )

        self.assertIsNone(score)
        self.assertTrue(needs_review)


if __name__ == "__main__":
    unittest.main()
