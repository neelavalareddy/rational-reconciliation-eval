"""Ten SYNTHETIC transactions small enough to check by hand.

sample_report/ holds the hand-derived results for this set, and
tests/test_worked_example.py checks the code against them.
"""

from datetime import date

from .models import (AUTO_POST, ESCALATE, SUSPENSE, BankTxn, Dataset, LedgerEntry, Truth)


def _bank(n, day, cents, text):
    return BankTxn("SYN-B-%02d" % n, date(2026, 6, day), cents, text)


def _ledger(n, day, cents, payee, memo):
    return LedgerEntry("SYN-L-%02d" % n, date(2026, 6, day), cents, payee, memo)


def _truth(n, account, ledger, action, scenario):
    return Truth("SYN-B-%02d" % n, account, tuple("SYN-L-%02d" % i for i in ledger),
                 action, scenario)


def worked_example():
    bank = (
        _bank(1, 3, -4900, "POS TASKLOOM 4821"),
        _bank(2, 8, -3210, "PARCELFOX 7710"),
        _bank(3, 10, -15000, "DESKMART 1188"),
        _bank(4, 12, -20000, "ADSPARK 3001"),
        _bank(5, 13, -20000, "ADSPARK 3002"),
        _bank(6, 15, -8800, "BAZAARLY MKTPLACE 9001"),
        _bank(7, 16, -31000, "MERIDIAN DENTAL PLAN 5512"),
        _bank(8, 18, -125000, "WIRE OUT REF 8821"),
        _bank(9, 30, -1500, "MONTHLY SERVICE FEE 1001"),
        _bank(10, 20, -42000, "JUNIPER VALE 6100"),
    )
    ledger = (
        _ledger(1, 3, -4900, "Taskloom", "software subscription"),
        _ledger(2, 5, -3210, "Parcelfox", "postage"),
        _ledger(3, 9, -9000, "Deskmart", "office supplies"),
        _ledger(4, 10, -6000, "Deskmart", "office supplies"),
        _ledger(5, 12, -20000, "Adspark", "campaign spend"),
        _ledger(6, 15, -8800, "Bazaarly Marketplace", "order"),
        _ledger(7, 16, -31000, "Meridian Dental Plan", "employee plan premium"),
        _ledger(8, 20, -42000, "Juniper & Vale", "contract review"),
        _ledger(9, 22, -7700, "Voltgrid", "power bill"),  # unpaid, no bank row
    )
    truth = (
        _truth(1, "6100", [1], AUTO_POST, "exact"),
        _truth(2, "6500", [2], AUTO_POST, "date_jitter"),
        _truth(3, "6250", [3, 4], AUTO_POST, "split_batch"),
        _truth(4, "6000", [5], AUTO_POST, "duplicate_original"),
        _truth(5, "6000", [], ESCALATE, "duplicate_charge"),
        _truth(6, "1500", [6], ESCALATE, "ambiguous_unresolvable"),
        _truth(7, "6150", [7], AUTO_POST, "exact"),
        _truth(8, SUSPENSE, [], ESCALATE, "unknown_counterparty"),
        _truth(9, "6050", [], AUTO_POST, "no_document_needed"),
        _truth(10, "6350", [8], AUTO_POST, "exact"),
    )
    return Dataset(0, bank, ledger, truth)
