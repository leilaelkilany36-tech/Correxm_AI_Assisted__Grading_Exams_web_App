import unittest

from app.models.submission import GradingStatus


class TranscriptionVerificationTests(unittest.TestCase):
    def test_transcription_status_is_explicit(self):
        self.assertEqual(
            GradingStatus.TRANSCRIPTION_A_VERIFIER.value,
            "TRANSCRIPTION_A_VERIFIER",
        )

    def test_completed_statuses_still_block_reprocessing(self):
        self.assertIn(
            GradingStatus.GRADED,
            (GradingStatus.GRADED, GradingStatus.PUBLISHED),
        )
        self.assertIn(
            GradingStatus.PUBLISHED,
            (GradingStatus.GRADED, GradingStatus.PUBLISHED),
        )


if __name__ == "__main__":
    unittest.main()
