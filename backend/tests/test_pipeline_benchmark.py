import unittest

from app.pipeline.benchmark import (
    DEFAULT_DATASET,
    edit_distance,
    run_benchmark,
)


class PipelineBenchmarkTests(unittest.TestCase):
    def test_edit_distance_handles_insertions_substitutions_and_empty_input(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance([], ["word"]), 1)

    def test_synthetic_dataset_reports_component_metrics(self):
        import json

        with DEFAULT_DATASET.open(encoding="utf-8") as dataset_file:
            dataset = json.load(dataset_file)

        report = run_benchmark(dataset)

        self.assertEqual(report["ocr"]["cases"], 3)
        self.assertGreater(report["ocr"]["character_error_rate"], 0)
        self.assertEqual(report["question_matching"]["cases"], 3)
        self.assertEqual(report["question_matching"]["correct"], 2)
        self.assertEqual(report["question_matching"]["missed"], 1)
        self.assertEqual(report["grading"]["within_tolerance"], 1)
        self.assertEqual(report["grading"]["out_of_range_predictions"], 1)
        self.assertEqual(report["subquestion_grading"]["correct"], 2)

    def test_empty_ocr_cases_produce_zero_error_rates(self):
        report = run_benchmark(
            {
                "ocr_cases": [],
                "matching_cases": [],
                "grading_cases": [],
                "subquestion_cases": [],
            }
        )

        self.assertEqual(report["ocr"]["character_error_rate"], 0)
        self.assertEqual(report["ocr"]["word_error_rate"], 0)
        self.assertEqual(report["grading"]["mean_absolute_error"], None)

    def test_negative_tolerance_is_rejected(self):
        with self.assertRaises(ValueError):
            run_benchmark(
                {
                    "ocr_cases": [],
                    "matching_cases": [],
                    "grading_cases": [],
                    "subquestion_cases": [],
                },
                tolerance=-0.1,
            )


if __name__ == "__main__":
    unittest.main()
