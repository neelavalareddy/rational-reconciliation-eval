"""Matching, categorization, duplicate and escalation tests (SYNTHETIC rows)."""

import unittest
from datetime import date

from recon_eval.agents import (baseline_agent, categorize, find_duplicates,
                               match_transactions, name_similarity, normalize,
                               reference_agent)
from recon_eval.models import AUTO_POST, ESCALATE, SUSPENSE, BankTxn, LedgerEntry


def bank(id, day, cents, text):
    return BankTxn(id, date(2026, 6, day), cents, text)


def doc(id, day, cents, payee, memo=""):
    return LedgerEntry(id, date(2026, 6, day), cents, payee, memo)


class TextTests(unittest.TestCase):
    def test_normalize_drops_noise_and_reference_numbers(self):
        self.assertEqual(normalize("POS Bazaarly MKTPLACE 4412"), "BAZAARLY MARKETPLACE")

    def test_name_similarity(self):
        self.assertEqual(name_similarity("NORTHWIND CLD SVC 12", "Northwind Cloud"), 1.0)
        self.assertEqual(name_similarity("NORTHWIND 12", "Northwind Cloud"), 0.5)
        self.assertEqual(name_similarity("TASKLOOM", "Adspark"), 0.0)


class MatchingTests(unittest.TestCase):
    def ids(self, banks, docs):
        return {k: m.ledger_ids for k, m in match_transactions(banks, docs).items()}

    def test_exact_match(self):
        self.assertEqual(self.ids([bank("b", 3, -4900, "TASKLOOM 1")],
                                  [doc("l", 3, -4900, "Taskloom")]), {"b": ("l",)})

    def test_date_lag_and_small_amount_difference(self):
        self.assertEqual(self.ids([bank("b", 7, -10100, "TASKLOOM 1")],
                                  [doc("l", 3, -10000, "Taskloom")]), {"b": ("l",)})

    def test_beyond_date_window_is_not_matched(self):
        self.assertEqual(self.ids([bank("b", 12, -4900, "TASKLOOM 1")],
                                  [doc("l", 3, -4900, "Taskloom")]), {})

    def test_opposite_direction_is_not_matched(self):
        self.assertEqual(self.ids([bank("b", 3, 4900, "TASKLOOM 1")],
                                  [doc("l", 3, -4900, "Taskloom")]), {})

    def test_inexact_amount_needs_vendor_evidence(self):
        self.assertEqual(self.ids([bank("b", 3, -10100, "WIRE OUT 1")],
                                  [doc("l", 3, -10000, "Taskloom")]), {})

    def test_vendor_name_breaks_amount_tie(self):
        docs = [doc("l1", 3, -4900, "Adspark"), doc("l2", 3, -4900, "Taskloom")]
        self.assertEqual(self.ids([bank("b", 3, -4900, "TASKLOOM 1")], docs), {"b": ("l2",)})

    def test_document_is_used_once(self):
        banks = [bank("b1", 3, -4900, "TASKLOOM 1"), bank("b2", 4, -4900, "TASKLOOM 2")]
        self.assertEqual(self.ids(banks, [doc("l", 3, -4900, "Taskloom")]), {"b1": ("l",)})

    def test_split_payment(self):
        docs = [doc("l1", 3, -5000, "Deskmart"), doc("l2", 4, -7000, "Deskmart"),
                doc("l3", 4, -900, "Deskmart")]
        self.assertEqual(self.ids([bank("b", 5, -12000, "DESKMART 1")], docs),
                         {"b": ("l1", "l2")})


class DuplicateTests(unittest.TestCase):
    def setUp(self):
        self.pair = [bank("b1", 3, -4900, "TASKLOOM 1"), bank("b2", 5, -4900, "TASKLOOM 2")]

    def test_undocumented_repeat_is_flagged(self):
        self.assertEqual(find_duplicates(self.pair, {"b1"}), {"b2"})
        self.assertEqual(find_duplicates(self.pair, {"b2"}), {"b1"})
        self.assertEqual(find_duplicates(self.pair, set()), {"b2"})

    def test_documented_repeat_is_legitimate(self):
        self.assertEqual(find_duplicates(self.pair, {"b1", "b2"}), set())

    def test_repeat_outside_window_is_ignored(self):
        late = [self.pair[0], bank("b2", 9, -4900, "TASKLOOM 2")]
        self.assertEqual(find_duplicates(late, {"b1"}), set())


class CategorizationTests(unittest.TestCase):
    def result(self, text, memo=None):
        docs = [] if memo is None else [doc("l", 3, -100, "x", memo)]
        return categorize(bank("b", 3, -100, text), docs)

    def test_vendor_rule(self):
        self.assertEqual(self.result("TASKLOOM 1")[:2], ("6100", 0.95))

    def test_ambiguous_vendor_uses_memo(self):
        self.assertEqual(self.result("OMNIRIDE 1", "ride to airport")[:2], ("6600", 0.90))
        self.assertEqual(self.result("OMNIRIDE 1", "lunch delivery")[:2], ("6200", 0.90))
        self.assertEqual(self.result("OMNIRIDE 1", "card receipt")[1], 0.50)

    def test_personal_cue(self):
        self.assertEqual(self.result("MERIDIAN AIR 1", "family vacation")[0], "3200")

    def test_vendor_memo_conflict_lowers_confidence(self):
        self.assertEqual(self.result("SKILLHARBOR 1", "software training course")[:2],
                         ("6750", 0.60))

    def test_unknown_vendor(self):
        self.assertEqual(self.result("WIRE OUT REF 1")[:2], (SUSPENSE, 0.10))


class EscalationTests(unittest.TestCase):
    def decide(self, banks, docs, **kwargs):
        return {d.bank_id: d for d in reference_agent(banks, docs, **kwargs)}

    def test_threshold_is_inclusive(self):
        banks, docs = [bank("b", 3, -4900, "TASKLOOM 1")], [doc("l", 3, -4900, "Taskloom")]
        self.assertEqual(self.decide(banks, docs, threshold=0.95)["b"].action, AUTO_POST)
        self.assertEqual(self.decide(banks, docs, threshold=0.96)["b"].action, ESCALATE)

    def test_missing_document_escalates_at_any_threshold(self):
        got = self.decide([bank("b", 3, -4900, "TASKLOOM 1")], [], threshold=0.0)["b"]
        self.assertEqual(got.action, ESCALATE)
        self.assertIn("no_supporting_document", got.reason)

    def test_large_amount_difference_matches_but_escalates(self):
        got = self.decide([bank("b", 3, -10800, "TASKLOOM 1")],
                          [doc("l", 3, -10000, "Taskloom")], threshold=0.0)["b"]
        self.assertEqual((got.ledger_ids, got.action), (("l",), ESCALATE))
        self.assertIn("amount_mismatch", got.reason)

    def test_duplicate_escalates_and_original_posts(self):
        got = self.decide([bank("b1", 3, -4900, "TASKLOOM 1"),
                           bank("b2", 4, -4900, "TASKLOOM 2")],
                          [doc("l", 3, -4900, "Taskloom")])
        self.assertEqual((got["b1"].action, got["b2"].action), (AUTO_POST, ESCALATE))
        self.assertIn("possible_duplicate", got["b2"].reason)

    def test_bank_fee_needs_no_document(self):
        got = self.decide([bank("b", 3, -1500, "MONTHLY SERVICE FEE 1")], [])["b"]
        self.assertEqual((got.account, got.action), ("6050", AUTO_POST))


class BaselineTests(unittest.TestCase):
    def test_requires_exact_date_and_never_escalates(self):
        banks = [bank("b1", 3, -4900, "TASKLOOM 1"), bank("b2", 4, -700, "MYSTERY 1")]
        docs = [doc("l1", 3, -4900, "Taskloom"), doc("l2", 3, -700, "Mystery")]
        got = baseline_agent(banks, docs)
        self.assertEqual([d.ledger_ids for d in got], [("l1",), ()])
        self.assertEqual([d.account for d in got], ["6100", SUSPENSE])
        self.assertEqual({d.action for d in got}, {AUTO_POST})


if __name__ == "__main__":
    unittest.main()
