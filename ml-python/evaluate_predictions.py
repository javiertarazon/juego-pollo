#!/usr/bin/env python3
"""Evaluate time-stamped predictions against the uniform-random baseline.

CSV columns: predicted_at, result_at, predicted_position, bone_count, bone_positions.
Use timezone-aware ISO-8601 timestamps and semicolon-separated bone positions.
Example: python evaluate_predictions.py holdout.csv --holdout-from 2026-01-01T00:00:00Z
"""

import argparse
import csv
import json
import math
import sys
from datetime import datetime
from typing import Optional
from pathlib import Path

BOARD_SIZE = 25
REQUIRED_COLUMNS = {
    "predicted_at",
    "result_at",
    "predicted_position",
    "bone_count",
    "bone_positions",
}


def parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp must include a timezone: {value}")
    return parsed


def parse_row(row: dict[str, str], line_number: int) -> tuple[datetime, bool, float]:
    try:
        predicted_at = parse_timestamp(row["predicted_at"])
        result_at = parse_timestamp(row["result_at"])
        position = int(row["predicted_position"])
        bone_count = int(row["bone_count"])
        bones = [int(value) for value in row["bone_positions"].split(";") if value]
    except (KeyError, ValueError) as error:
        raise ValueError(f"Invalid value on CSV line {line_number}: {error}") from error

    if predicted_at >= result_at:
        raise ValueError(f"Prediction must precede the result on CSV line {line_number}")
    if not 1 <= position <= BOARD_SIZE:
        raise ValueError(f"Predicted position out of range on CSV line {line_number}")
    if not 1 <= bone_count < BOARD_SIZE:
        raise ValueError(f"Bone count out of range on CSV line {line_number}")
    if len(bones) != bone_count or len(set(bones)) != bone_count:
        raise ValueError(f"Bone list must contain exactly bone_count unique positions on CSV line {line_number}")
    if any(bone < 1 or bone > BOARD_SIZE for bone in bones):
        raise ValueError(f"Bone position out of range on CSV line {line_number}")

    baseline = 1 - bone_count / BOARD_SIZE
    return predicted_at, position not in bones, baseline


def wilson_interval(successes: int, total: int, z_score: float = 1.96) -> tuple[float, float]:
    if total == 0:
        raise ValueError("At least one holdout prediction is required")
    rate = successes / total
    denominator = 1 + z_score**2 / total
    center = (rate + z_score**2 / (2 * total)) / denominator
    margin = z_score * math.sqrt(
        rate * (1 - rate) / total + z_score**2 / (4 * total**2)
    ) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def evaluate(path: Path, holdout_from: datetime, holdout_until: Optional[datetime]) -> dict:
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

        rows = [parse_row(row, index) for index, row in enumerate(reader, start=2)]

    holdout = [
        row for row in rows
        if row[0] >= holdout_from and (holdout_until is None or row[0] < holdout_until)
    ]
    if not holdout:
        raise ValueError("No predictions fall inside the requested holdout window")

    successes = sum(1 for _, success, _ in holdout if success)
    total = len(holdout)
    lower, upper = wilson_interval(successes, total)
    baseline = sum(row[2] for row in holdout) / total

    return {
        "holdout_predictions": total,
        "observed_hit_rate": successes / total,
        "uniform_random_baseline": baseline,
        "observed_minus_baseline": successes / total - baseline,
        "observed_hit_rate_wilson_95_percent": [lower, upper],
        "baseline_inside_interval": lower <= baseline <= upper,
        "interpretation": (
            "No evidence of a predictive advantage in this holdout."
            if lower <= baseline <= upper
            else "Observed difference needs independent replication; it is not proof of future advantage."
        ),
        "warning": (
            "Only predictions timestamped before outcomes are included. "
            "Confirm that training data also excludes the holdout period. "
            "This analysis does not establish profitability or predict future boards."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument(
        "--holdout-from",
        required=True,
        help="ISO-8601 timestamp (with timezone) marking the start of the untouched evaluation period",
    )
    parser.add_argument(
        "--holdout-until",
        help="Optional exclusive ISO-8601 end timestamp (with timezone)",
    )
    args = parser.parse_args()

    try:
        report = evaluate(
            args.csv_file,
            parse_timestamp(args.holdout_from),
            parse_timestamp(args.holdout_until) if args.holdout_until else None,
        )
    except (OSError, ValueError) as error:
        print(f"Evaluation failed: {error}", file=sys.stderr)
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
