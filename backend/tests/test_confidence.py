import unittest
from unittest.mock import patch

from app.pipeline.confidence import (
    average_similarity,
    combined_confidence,
    confidence_threshold,
    should_require_review,
    text_similarity,
)


class ConfidenceTests(unittest.TestCase):
    def test_identical_text_has_full_similarity(self):
        self.assertEqual(text_similarity("Bonjour tout le monde", "bonjour tout le monde"), 1.0)

    def test_different_readings_have_lower_similarity(self):
        similarity = text_similarity(
            "Question un calculer la somme",
            "Autre texte complètement différent",
        )
        self.assertLess(similarity, 0.5)

    def test_average_similarity_of_identical_readings_is_one(self):
        self.assertEqual(
            average_similarity(["Même texte", "Même texte"]),
            1.0,
        )

    def test_combined_confidence_is_capped_and_scaled(self):
        confidence = combined_confidence(
            ocr_similarity=1.0,
            structured_question_count=4,
            matched_question_count=4,
            grading_passes_consistent=True,
        )
        self.assertEqual(confidence, 1.0)

    def test_low_confidence_requires_review(self):
        self.assertTrue(should_require_review(0.60, threshold=0.75))
        self.assertFalse(should_require_review(0.80, threshold=0.75))

    def test_threshold_comes_from_environment_and_is_capped(self):
        with patch.dict(
            "os.environ",
            {"CONFIDENCE_THRESHOLD": "1.50"},
            clear=False,
        ):
            self.assertEqual(confidence_threshold(), 1.0)


if __name__ == "__main__":
    unittest.main()
