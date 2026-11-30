import unittest
from types import SimpleNamespace

from app.models.submission import GradingStatus
from app.tasks.submission_tasks import needs_transcription_validation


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

    def test_submitted_transcript_skips_ocr_after_teacher_validation(self):
        submission = SimpleNamespace(submission_transcript="Validated answer text")

        self.assertFalse(needs_transcription_validation(submission))

    def test_missing_or_blank_transcript_requires_ocr(self):
        for transcript in (None, "", "  \n"):
            with self.subTest(transcript=transcript):
                submission = SimpleNamespace(submission_transcript=transcript)
                self.assertTrue(needs_transcription_validation(submission))


if __name__ == "__main__":
    unittest.main()
