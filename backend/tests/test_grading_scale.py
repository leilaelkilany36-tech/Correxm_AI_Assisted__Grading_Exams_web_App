import unittest

from app.pipeline.grading_scale import clamp_question_score, scale_score_to_total


class GradingScaleTests(unittest.TestCase):
    def test_question_score_is_capped_and_rounded(self):
        self.assertEqual(clamp_question_score(8.756, 5), 5.0)
        self.assertEqual(clamp_question_score(1.235, 5), 1.24)

    def test_question_score_cannot_be_negative(self):
        self.assertEqual(clamp_question_score(-1.5, 5), 0.0)

    def test_unavailable_question_score_stays_unavailable(self):
        self.assertIsNone(clamp_question_score(None, 5))

    def test_scales_rubric_points_to_exam_total(self):
        self.assertEqual(scale_score_to_total(15, 30, 20), 10.0)

    def test_scaled_score_is_rounded_and_capped(self):
        self.assertEqual(scale_score_to_total(2, 3, 20), 13.33)
        self.assertEqual(scale_score_to_total(40, 30, 20), 20.0)

    def test_invalid_rubric_is_rejected(self):
        with self.assertRaises(ValueError):
            scale_score_to_total(1, 0, 20)


if __name__ == "__main__":
    unittest.main()
