import unittest
from types import SimpleNamespace

from app.pipeline.question_matching import (
    QuestionMatcher,
    normalize_question_number,
)


def question(number, text):
    return SimpleNamespace(question_number=number, text=text)


class QuestionMatchingTests(unittest.TestCase):
    def test_normalizes_common_ocr_question_number_variants(self):
        variants = (
            "1.a",
            "1a",
            "1-a",
            "Question 1.a",
            "Q1.a",
            "Q.1.a",
            "Q-1.a",
        )
        self.assertEqual(
            {normalize_question_number(value) for value in variants},
            {("1", "a")},
        )
        self.assertNotEqual(
            normalize_question_number("1.10"),
            normalize_question_number("110"),
        )

    def test_matches_by_normalized_number_when_text_agrees(self):
        numbered_question = question("1.a", "Question about sets")
        matcher = QuestionMatcher([numbered_question])

        self.assertIs(
            matcher.match("Q1-a", "Question about sets"),
            numbered_question,
        )

    def test_rejects_conflicting_unique_number_and_text_matches(self):
        numbered_question = question("1.a", "Question about sets")
        text_question = question("2", "Question about functions")
        matcher = QuestionMatcher([numbered_question, text_question])

        self.assertIsNone(
            matcher.match("Q1-a", "Question about functions")
        )

    def test_falls_back_to_normalized_question_text(self):
        exam_question = question("1.a", "Quelle est la définition d'un ensemble ?")
        matcher = QuestionMatcher([exam_question])

        result = matcher.match("Q1-b", "QUELLE EST LA DEFINITION D UN ENSEMBLE")

        self.assertIs(result, exam_question)

    def test_falls_back_to_text_when_ocr_did_not_read_a_number(self):
        exam_question = question("1.a", "Question about sets")
        matcher = QuestionMatcher([exam_question])

        self.assertIs(matcher.match("", "Question about sets"), exam_question)

    def test_matches_child_number_using_parent_context(self):
        exam_subquestion = question("1.a", "Prove the assertion")
        matcher = QuestionMatcher([exam_subquestion])

        self.assertIs(
            matcher.match("a", "Prove the assertion", parent_question_number="1"),
            exam_subquestion,
        )

    def test_uses_text_fallback_if_normalized_number_is_ambiguous(self):
        first_question = question("1.a", "Question sur les ensembles")
        second_question = question("1-a", "Question sur les fonctions")
        matcher = QuestionMatcher([first_question, second_question])

        self.assertIs(
            matcher.match("Q1a", "Question sur les fonctions"),
            second_question,
        )

    def test_returns_no_match_for_ambiguous_number_and_text(self):
        first_question = question("1.a", "Même question")
        second_question = question("1-a", "Même question")
        matcher = QuestionMatcher([first_question, second_question])

        self.assertIsNone(matcher.match("Q1a", "Même question"))

    def test_returns_no_match_when_number_and_text_do_not_match(self):
        matcher = QuestionMatcher([question("2", "Question unique")])

        self.assertIsNone(matcher.match("Q1.a", "Autre question"))


if __name__ == "__main__":
    unittest.main()
