"""SYNTHETIC dataset shape and end-to-end invariants."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from recon_eval.data import SCENARIO_COUNTS, fingerprint, generate, write_dataset
from recon_eval.models import CHART_OF_ACCOUNTS
from recon_eval.report import build_report, render_markdown


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate()

    def test_sizes(self):
        self.assertEqual(len(CHART_OF_ACCOUNTS), 25)
        self.assertEqual(len(self.data.bank), 300)
        self.assertEqual(len(self.data.ledger), 300)

    def test_scenario_mix(self):
        self.assertEqual(Counter(t.scenario for t in self.data.truth),
                         Counter(SCENARIO_COUNTS))

    def test_same_seed_same_data(self):
        self.assertEqual(fingerprint(self.data), fingerprint(generate()))
        self.assertNotEqual(fingerprint(self.data), fingerprint(generate(1)))

    def test_truth_references_exist(self):
        ledger_ids = {e.id for e in self.data.ledger}
        self.assertEqual([t.bank_id for t in self.data.truth],
                         [b.id for b in self.data.bank])
        for t in self.data.truth:
            self.assertIn(t.account, CHART_OF_ACCOUNTS)
            self.assertLessEqual(set(t.ledger_ids), ledger_ids)

    def test_split_documents_sum_to_payment(self):
        amounts = {e.id: e.amount_cents for e in self.data.ledger}
        for b, t in zip(self.data.bank, self.data.truth):
            if t.scenario == "split_batch":
                self.assertEqual(sum(amounts[i] for i in t.ledger_ids), b.amount_cents)

    def test_everything_is_marked_synthetic(self):
        self.assertTrue(all(r.id.startswith("SYN-") for r in self.data.bank + self.data.ledger))
        with tempfile.TemporaryDirectory() as folder:
            for name in write_dataset(self.data, folder):
                body = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
                self.assertIn("SYNTHETIC", body["notice"])


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build_report(generate())

    def test_reference_is_safer_than_baseline(self):
        ref, base = self.report["reference"], self.report["baseline"]
        self.assertLess(ref["auto_post"]["error_rate"], base["auto_post"]["error_rate"])
        self.assertGreater(ref["matching"]["recall"], base["matching"]["recall"])
        self.assertEqual(base["escalation"]["recall"], 0.0)

    def test_raising_threshold_never_raises_coverage(self):
        coverage = [s["coverage"] for s in self.report["threshold_sweep"]]
        self.assertEqual(coverage, sorted(coverage, reverse=True))

    def test_report_serializes(self):
        json.dumps(self.report)
        self.assertIn("SYNTHETIC", render_markdown(self.report))


if __name__ == "__main__":
    unittest.main()
