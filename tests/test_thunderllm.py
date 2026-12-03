"""Check the published paired comparisons against both translations."""

import csv
from pathlib import Path
from statistics import median
import unittest


RUNTIME = Path(__file__).resolve().parents[1] / "docs" / "runtime"


def table(name):
    with (RUNTIME / "data" / f"{name}-pairs.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


class MeasurementTests(unittest.TestCase):
    def test_pair_counts(self):
        for name, count in [
            ("long-context", 16), ("reuse", 16), ("slots", 4),
            ("dflash", 8), ("cuda-graphs", 4),
        ]:
            self.assertEqual(len(table(name)), count, name)

    def test_single_factor_results(self):
        for name, label, placement, target in [
            ("dflash", "DFlash2", "single-v100", "V100"),
            ("dflash", "DFlash2", "layer", "Split"),
            ("cuda-graphs", "CUDA Graphs", "single-v100", "V100"),
        ]:
            rows = [r for r in table(name) if r["placement"] == placement]
            self.assertEqual(len({(r["pair"], r["workload"]) for r in rows}), 4)
            matches = sum(r["identical_output"] == "True" for r in rows)
            values = []
            for metric in ("wall_s", "decode_ms"):
                change = median(
                    100 * (float(r["on_" + metric]) / float(r["off_" + metric]) - 1)
                    for r in rows
                )
                values.append(f"{change:.2f}%".replace("-", "−"))
            summary = f"| {label} | {target} | {values[0]} | {values[1]} | {matches}/4 |"
            for suffix, decimal in [("", "."), (".ru", ",")]:
                page = (RUNTIME / f"thunderllm{suffix}.md").read_text(encoding="utf-8")
                self.assertIn(summary.replace(".", decimal), page.splitlines())
