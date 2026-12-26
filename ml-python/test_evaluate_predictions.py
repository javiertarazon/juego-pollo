import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from evaluate_predictions import evaluate, parse_row, parse_timestamp


class PredictionEvaluationTests(unittest.TestCase):
    def test_rejects_predictions_recorded_after_result(self):
        row = {
            "predicted_at": "2026-01-02T00:00:00Z",
            "result_at": "2026-01-01T00:00:00Z",
            "predicted_position": "7",
            "bone_count": "4",
            "bone_positions": "1;2;3;4",
        }
        with self.assertRaisesRegex(ValueError, "must precede"):
            parse_row(row, 2)

    def test_measures_holdout_accuracy_against_expected_uniform_baseline(self):
        records = [
            {
                "predicted_at": "2026-02-01T00:00:00Z",
                "result_at": "2026-02-01T00:01:00Z",
                "predicted_position": "7",
                "bone_count": "4",
                "bone_positions": "1;2;3;4",
            },
            {
                "predicted_at": "2026-02-02T00:00:00Z",
                "result_at": "2026-02-02T00:01:00Z",
                "predicted_position": "7",
                "bone_count": "4",
                "bone_positions": "7;8;9;10",
            },
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "holdout.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=records[0].keys())
                writer.writeheader()
                writer.writerows(records)

            report = evaluate(
                path,
                datetime.fromisoformat("2026-02-01T00:00:00+00:00"),
                None,
            )

        self.assertEqual(report["holdout_predictions"], 2)
        self.assertEqual(report["observed_hit_rate"], 0.5)
        self.assertAlmostEqual(report["uniform_random_baseline"], 0.84)
        self.assertTrue(report["baseline_inside_interval"])


if __name__ == "__main__":
    unittest.main()
