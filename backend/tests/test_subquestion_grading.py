import unittest

from app.pipeline.subquestion_grading import aggregate_subquestion_scores


class SubQuestionGradingTests(unittest.TestCase):
    def test_parent_score_is_sum_of_all_subquestion_scores(self):
        self.assertEqual(aggregate_subquestion_scores([1.5, 2.0, 0.5], 3), 4.0)

    def test_parent_score_is_unavailable_when_a_subquestion_is_ungraded(self):
        self.assertIsNone(aggregate_subquestion_scores([1.0, None], 2))

    def test_parent_score_is_unavailable_when_a_subquestion_is_missing(self):
        self.assertIsNone(aggregate_subquestion_scores([1.0], 2))

    def test_parent_score_is_unavailable_when_no_subquestions_are_expected(self):
        self.assertIsNone(aggregate_subquestion_scores([], 0))


if __name__ == "__main__":
    unittest.main()
