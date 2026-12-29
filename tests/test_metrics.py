"""Metric math on four small decisions with known answers."""

import unittest

from recon_eval.metrics import calibration, evaluate, f1_score, pair_up, ratio
from recon_eval.models import AUTO_POST, ESCALATE, Decision, Truth

TRUTHS = [
    Truth("b1", "6100", ("l1",), AUTO_POST, "s"),
    Truth("b2", "6200", ("l2", "l3"), AUTO_POST, "s"),
    Truth("b3", "6250", (), ESCALATE, "s"),
    Truth("b4", "6600", ("l4",), ESCALATE, "s"),
]
DECISIONS = [
    Decision("b1", "6100", ("l1",), AUTO_POST, 0.9, ""),   # right
    Decision("b2", "6200", ("l2",), AUTO_POST, 0.9, ""),   # half the split missing
    Decision("b3", "6100", ("l9",), AUTO_POST, 0.8, ""),   # wrong in every way
    Decision("b4", "6600", ("l4",), ESCALATE, 0.3, ""),    # right to escalate
]


class HelperTests(unittest.TestCase):
    def test_zero_denominator_is_none(self):
        self.assertIsNone(ratio(0, 0))
        self.assertIsNone(f1_score(None, 0.0))
        self.assertEqual(f1_score(0.0, 0.0), 0.0)

    def test_missing_or_repeated_decisions_are_rejected(self):
        with self.assertRaises(ValueError):
            pair_up(DECISIONS[:3], TRUTHS)
        with self.assertRaises(ValueError):
            pair_up(DECISIONS + DECISIONS[:1], TRUTHS)


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        self.result = evaluate(DECISIONS, TRUTHS)

    def test_categorization(self):
        self.assertEqual(self.result["categorization_accuracy"], 0.75)

    def test_matching(self):
        m = self.result["matching"]  # 3 correct of 4 predicted, 4 true
        self.assertEqual((m["precision"], m["recall"], m["f1"]), (0.75, 0.75, 0.75))

    def test_auto_post(self):
        a = self.result["auto_post"]
        self.assertEqual((a["posted"], a["wrong"], a["coverage"]), (3, 2, 0.75))
        self.assertAlmostEqual(a["error_rate"], 2 / 3)
        self.assertEqual((a["wrong_account"], a["wrong_match"], a["should_have_escalated"]),
                         (1, 2, 1))

    def test_escalation(self):
        e = self.result["escalation"]
        self.assertEqual((e["precision"], e["recall"]), (1.0, 0.5))

    def test_never_escalating_has_undefined_precision(self):
        never = [Decision(d.bank_id, d.account, d.ledger_ids, AUTO_POST, 1.0, "")
                 for d in DECISIONS]
        e = evaluate(never, TRUTHS)["escalation"]
        self.assertIsNone(e["precision"])
        self.assertEqual(e["recall"], 0.0)

    def test_breakdown_by_account(self):
        row = self.result["by_account"]["6250 Office Supplies"]
        self.assertEqual((row["count"], row["categorization_accuracy"],
                          row["wrong_auto_posts"]), (1, 0.0, 1))
        self.assertIsNone(row["match_recall"])


class CalibrationTests(unittest.TestCase):
    def test_buckets_and_error(self):
        result = calibration(pair_up(DECISIONS, TRUTHS))
        counts = [b["count"] for b in result["buckets"]]
        self.assertEqual(counts, [0, 1, 0, 0, 1, 2])  # 0.8 and 0.9 go up a bucket
        top = result["buckets"][-1]
        self.assertAlmostEqual(top["mean_confidence"], 0.9)
        self.assertAlmostEqual(top["observed_safe"], 0.5)
        # (1*|0.3-0| + 1*|0.8-0| + 2*|0.9-0.5|) / 4
        self.assertAlmostEqual(result["expected_calibration_error"], 0.475)

    def test_confidence_of_one_is_counted(self):
        pairs = [(Decision("b1", "6100", ("l1",), AUTO_POST, 1.0, ""), TRUTHS[0])]
        self.assertEqual(calibration(pairs)["buckets"][-1]["count"], 1)


if __name__ == "__main__":
    unittest.main()
