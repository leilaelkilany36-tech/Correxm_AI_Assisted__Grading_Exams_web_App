import unittest

from app.pipeline.benchmark import (
    DEFAULT_DATASET,
    edit_distance,
    run_benchmark,
)


class PipelineBenchmarkTests(unittest.TestCase):
    @staticmethod
    def _empty_dataset(ocr_cases):
        return {
            "ocr_cases": ocr_cases,
            "matching_cases": [],
            "grading_cases": [],
            "subquestion_cases": [],
        }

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
        report = run_benchmark(self._empty_dataset([]))

        self.assertEqual(report["ocr"]["character_error_rate"], 0)
        self.assertEqual(report["ocr"]["word_error_rate"], 0)
        self.assertIsNone(report["ocr_model_selection"]["recommended_model"])
        self.assertEqual(report["grading"]["mean_absolute_error"], None)

    def test_recommends_model_with_lowest_character_error_rate(self):
        cases = [
            {
                "reference": "mot manuscrit",
                "prediction": "",
                "model_predictions": {
                    "model-a": "mot manuscrit",
                    "model-b": "m0t manuscrit",
                },
            },
            {
                "reference": "texte lisible",
                "prediction": "",
                "model_predictions": {
                    "model-a": "texte lisible",
                    "model-b": "texte lisib1e",
                },
            },
        ]

        report = run_benchmark(self._empty_dataset(cases))

        selection = report["ocr_model_selection"]
        self.assertEqual(selection["recommended_model"], "model-a")
        self.assertEqual(selection["models"]["model-a"]["character_error_rate"], 0)
        self.assertEqual(selection["models"]["model-a"]["cases"], 2)
        self.assertGreater(selection["models"]["model-b"]["character_error_rate"], 0)

    def test_model_comparison_requires_same_candidates_for_each_case(self):
        cases = [
            {
                "reference": "réponse",
                "prediction": "",
                "model_predictions": {"model-a": "réponse", "model-b": "réponse"},
            },
            {
                "reference": "autre",
                "prediction": "",
                "model_predictions": {"model-a": "autre"},
            },
        ]

        with self.assertRaisesRegex(ValueError, "same models"):
            run_benchmark(self._empty_dataset(cases))

    def test_negative_tolerance_is_rejected(self):
        with self.assertRaises(ValueError):
            run_benchmark(self._empty_dataset([]), tolerance=-0.1)


if __name__ == "__main__":
    unittest.main()
