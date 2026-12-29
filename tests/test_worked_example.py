"""Check the code against the HAND-DERIVED numbers in sample_report/."""

import json
import unittest
from pathlib import Path

from recon_eval.report import build_report
from recon_eval.worked_example import worked_example

SAMPLE = Path(__file__).resolve().parent.parent / "sample_report" / "hand_derived_sample.json"


class WorkedExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        cls.report = build_report(worked_example())

    def compare(self, expected, actual, path):
        """Every value in the sample must be reproduced by the code."""
        if isinstance(expected, dict):
            for key, value in expected.items():
                self.compare(value, actual[key], path + "." + key)
        elif isinstance(expected, list):
            self.assertEqual(len(expected), len(actual), path)
            for i, value in enumerate(expected):
                self.compare(value, actual[i], "%s[%d]" % (path, i))
        elif isinstance(expected, float):
            self.assertIsNotNone(actual, path)
            self.assertAlmostEqual(expected, actual, places=4, msg=path)
        else:
            self.assertEqual(expected, actual, path)

    def test_reference(self):
        self.compare(self.sample["reference"], self.report["reference"], "reference")

    def test_baseline(self):
        self.compare(self.sample["baseline"], self.report["baseline"], "baseline")


if __name__ == "__main__":
    unittest.main()
