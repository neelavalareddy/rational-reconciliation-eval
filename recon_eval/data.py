"""Deterministic generator for the SYNTHETIC dataset (300 bank / 300 ledger).

Labelling policy used for the ground truth:
  * auto_post: documented, unambiguous, amount within 2% of the document(s).
    Bank fees and interest need no document.
  * escalate: no document, unknown counterparty, amount off by more than 2%,
    partial payment, repeated charge with one document, personal spend, or a
    vendor whose account cannot be determined from the text available.
"""

import hashlib
import json
import random
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

from . import SYNTHETIC_NOTICE
from .models import (
    AUTO_POST,
    CHART_OF_ACCOUNTS,
    ESCALATE,
    SUSPENSE,
    BankTxn,
    Dataset,
    LedgerEntry,
    Truth,
)

DEFAULT_SEED = 20260601
MONTH_START = date(2026, 6, 1)

# Number of bank transactions per scenario; sums to 300.
SCENARIO_COUNTS = {
    "exact": 93,
    "date_jitter": 45,
    "amount_jitter": 25,
    "split_batch": 12,
    "installment": 8,
    "duplicate_original": 10,
    "duplicate_charge": 10,
    "legit_repeat": 12,
    "ambiguous_resolvable": 16,
    "ambiguous_unresolvable": 14,
    "personal": 14,
    "personal_disguised": 5,
    "missing_receipt": 10,
    "amount_mismatch": 8,
    "no_document_needed": 8,
    "unknown_counterparty": 10,
}
OUTSTANDING_LEDGER = 31  # documents with no bank transaction yet

# (payee, bank descriptor, true account, memos, low $, high $). All fictional.
SPEND_VENDORS = [
    ("Northwind Cloud", "NORTHWIND CLD SVC", "5100", ("hosting usage",), 80, 2400),
    ("Stackforge", "STACKFORGE", "5100", ("server usage",), 40, 900),
    ("Taskloom", "TASKLOOM", "6100", ("software subscription", "team plan"), 20, 400),
    ("Pixelkiln", "PIXELKILN", "6100", ("design software", "annual plan"), 20, 600),
    ("Ledgerleaf", "LEDGERLEAF", "6100", ("bookkeeping software",), 30, 200),
    ("Adspark", "ADSPARK", "6000", ("campaign spend",), 100, 3000),
    ("Brightboard Media", "BRIGHTBOARD MEDIA", "6000", ("billboard campaign",), 300, 2500),
    ("Happy Pet Media", "HAPPY PET MEDIA", "6000", ("sponsored campaign",), 100, 900),
    ("Meridian Air", "MERIDIAN AIR", "6600", ("flight to client site",), 150, 900),
    ("Meridian Dental Plan", "MERIDIAN DENTAL PLAN", "6150", ("employee plan premium",), 150, 700),
    ("Stayloft Hotels", "STAYLOFT HOTELS", "6600", ("client visit lodging",), 120, 900),
    ("Railhop", "RAILHOP", "6600", ("train tickets",), 20, 250),
    ("Parcelfox", "PARCELFOX", "6500", ("postage", "shipping labels"), 10, 300),
    ("Ferropost", "FERROPOST", "6500", ("overnight shipping",), 15, 250),
    ("Halcyon Freight", "HALCYON FREIGHT", "6500", ("pallet shipping",), 150, 1200),
    ("Voltgrid", "VOLTGRID", "6650", ("power bill",), 80, 600),
    ("Voltgrid EV Charging", "VOLTGRID EV CHARGING", "6700", ("fleet charging session",), 15, 90),
    ("Clearbrook Water", "CLEARBROOK WATER", "6650", ("water bill",), 40, 200),
    ("Tellwave", "TELLWAVE", "6550", ("phone lines",), 50, 400),
    ("Fiberlane", "FIBERLANE", "6550", ("office internet",), 60, 300),
    ("Papertrail Supply", "PAPERTRAIL SUPPLY", "6250", ("office supplies",), 10, 300),
    ("Deskmart", "DESKMART", "6250", ("office supplies", "printer toner"), 15, 500),
    ("Redwood Kitchen Supplies", "REDWOOD KITCHEN SUPPLIES", "6250", ("breakroom supplies",), 20, 250),
    ("Shieldpoint", "SHIELDPOINT", "6150", ("liability insurance",), 200, 1500),
    ("Payrolla", "PAYROLLA", "6300", ("semi-monthly payroll run",), 4000, 18000),
    ("Hartwell Accounting", "HARTWELL ACCTG", "6350", ("quarterly review",), 300, 2500),
    ("Juniper & Vale", "JUNIPER VALE", "6350", ("contract review",), 300, 3000),
    ("Keystone Property", "KEYSTONE PROPERTY", "6400", ("office rent",), 2500, 6000),
    ("Brightwater Plumbing", "BRIGHTWATER PLUMBING", "6450", ("sink repair",), 90, 700),
    ("Fuelstop", "FUELSTOP", "6700", ("van fuel",), 25, 120),
    ("Skillharbor", "SKILLHARBOR", "6750", ("workshop seats", "software training course"), 50, 900),
    ("Golden Spoon Diner", "GOLDEN SPOON DINER", "6200", ("client lunch", "team dinner"), 15, 250),
    ("Corner Cafe", "CORNER CAFE", "6200", ("breakfast with candidate",), 6, 60),
    ("Olive Branch Bistro", "OLIVE BRANCH BISTRO", "6200", ("client lunch",), 25, 220),
    ("Tamsin Okoro", "TAMSIN OKORO", "5000", ("contractor hours",), 400, 4000),
    ("Lumen Consulting", "LUMEN CONSULTING", "5000", ("contractor milestone",), 500, 5000),
]

CUSTOMERS = [
    ("Harborlight Studios", "HARBORLIGHT STUDIOS CUSTOMER PMT"),
    ("Quarry Lane Bakery", "QUARRY LANE BAKERY CUSTOMER PMT"),
    ("Finch and Alder", "FINCH ALDER CUSTOMER PMT"),
]

# (payee, descriptor, ((account, telling memos), ...), low $, high $)
AMBIGUOUS_VENDORS = [
    ("Bazaarly Marketplace", "BAZAARLY MKTPLACE",
     (("1500", ("laptop dock", "external monitor")),
      ("6250", ("printer paper", "desk organizers"))), 20, 900),
    ("Omniride", "OMNIRIDE",
     (("6600", ("ride to airport", "client site trip")),
      ("6200", ("lunch delivery", "dinner order"))), 12, 90),
    ("Cloudberry", "CLOUDBERRY",
     (("5100", ("compute instances", "storage buckets")),
      ("6100", ("workspace seats", "office suite licenses"))), 30, 700),
    ("Costwell Warehouse", "COSTWELL WHSE",
     (("6200", ("snacks for team meeting",)),
      ("6250", ("cleaning supplies",))), 30, 400),
]
VAGUE_MEMOS = ("order", "misc purchase", "card receipt")

PERSONAL_VENDORS = [
    ("Streamnest", "STREAMNEST", "home streaming plan"),
    ("Pawsome Pet Clinic", "PAWSOME PET CLINIC", "vet visit"),
    ("Little Sprouts Daycare", "LITTLE SPROUTS DAYCARE", "weekly care"),
    ("Zenfit Gym", "ZENFIT GYM", "membership"),
    ("Velvet Thread", "VELVET THREAD", "jacket"),
]

# Personal spending at vendors that normally look like business vendors.
PERSONAL_DISGUISED = [
    ("Golden Spoon Diner", "GOLDEN SPOON DINER", "birthday dinner for sister"),
    ("Meridian Air", "MERIDIAN AIR", "family vacation"),
    ("Deskmart", "DESKMART", "kids school supplies"),
    ("Fuelstop", "FUELSTOP", "road trip weekend"),
    ("Stayloft Hotels", "STAYLOFT HOTELS", "anniversary weekend"),
]

UNKNOWN_DESCRIPTORS = (
    "WIRE OUT REF", "ACH DEBIT MISC", "CHECK", "COUNTER WITHDRAWAL", "P2P TRANSFER",
)


class _Builder:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self._used_amounts = set()
        self.bank = []
        self.ledger = []

    def amount(self, low, high):
        """Unique dollar range draw, so accidental exact collisions don't occur."""
        while True:
            cents = self.rng.randint(low * 100, high * 100)
            if cents not in self._used_amounts:
                self._used_amounts.add(cents)
                return cents

    def day(self):
        return self.rng.randint(0, 24)  # leaves room for posting lag in June

    def add_ledger(self, day, cents, payee, memo):
        self.ledger.append((day, cents, payee, memo))
        return len(self.ledger) - 1

    def add_bank(self, day, cents, descriptor, scenario, account, docs, action):
        prefix = self.rng.choice(("", "", "POS ", "ACH "))
        text = "%s%s %d" % (prefix, descriptor, self.rng.randint(1000, 9999))
        self.bank.append((day, cents, text, scenario, account, tuple(docs), action))

    def clean_item(self):
        """One ordinary documented item: (payee, descriptor, account, memo, cents)."""
        if self.rng.random() < 0.10:
            payee, descriptor = self.rng.choice(CUSTOMERS)
            return payee, descriptor, "4000", "customer invoice", self.amount(500, 9000)
        return self.spend_item()

    def spend_item(self):
        payee, descriptor, account, memos, low, high = self.rng.choice(SPEND_VENDORS)
        return payee, descriptor, account, self.rng.choice(memos), -self.amount(low, high)


def _build_clean(b):
    rng = b.rng
    for scenario in ("exact", "date_jitter", "amount_jitter", "amount_mismatch"):
        for _ in range(SCENARIO_COUNTS[scenario]):
            payee, descriptor, account, memo, cents = b.clean_item()
            day = b.day()
            doc = b.add_ledger(day, cents, payee, memo)
            lag, bank_cents, action = 0, cents, AUTO_POST
            if scenario == "date_jitter":
                lag = rng.randint(1, 5)
            elif scenario == "amount_jitter":
                lag = rng.randint(0, 2)
                bank_cents = round(cents * (1 + rng.choice((-1, 1)) * rng.uniform(0.003, 0.018)))
            elif scenario == "amount_mismatch":
                lag = rng.randint(0, 2)
                bank_cents = round(cents * (1 + rng.choice((-1, 1)) * rng.uniform(0.05, 0.15)))
                action = ESCALATE
            b.add_bank(day + lag, bank_cents, descriptor, scenario, account, [doc], action)


def _build_multi(b):
    rng = b.rng
    # One payment covering two or three documents.
    for i in range(SCENARIO_COUNTS["split_batch"]):
        payee, descriptor, account, memos, low, high = rng.choice(SPEND_VENDORS)
        day, docs, total = b.day(), [], 0
        for part in range(2 + i % 2):
            cents = -b.amount(low, high)
            total += cents
            docs.append(b.add_ledger(day + part, cents, payee, rng.choice(memos)))
        b.add_bank(day + 3, total, descriptor, "split_batch", account, docs, AUTO_POST)

    # One document paid in two parts: a partial payment needs a person.
    for _ in range(SCENARIO_COUNTS["installment"] // 2):
        payee, descriptor, account, memo, cents = b.spend_item()
        day = b.day()
        doc = b.add_ledger(day, cents, payee, memo)
        first = round(cents * 0.6)
        b.add_bank(day, first, descriptor, "installment", account, [doc], ESCALATE)
        b.add_bank(day + 4, cents - first, descriptor, "installment", account, [doc], ESCALATE)

    # Charged twice, one document.
    for _ in range(SCENARIO_COUNTS["duplicate_charge"]):
        payee, descriptor, account, memo, cents = b.spend_item()
        day = b.day()
        doc = b.add_ledger(day, cents, payee, memo)
        b.add_bank(day, cents, descriptor, "duplicate_original", account, [doc], AUTO_POST)
        b.add_bank(day + rng.randint(1, 2), cents, descriptor, "duplicate_charge",
                   account, [], ESCALATE)

    # Looks like a duplicate, but each charge has its own document.
    for _ in range(SCENARIO_COUNTS["legit_repeat"] // 2):
        payee, descriptor, account, memo, cents = b.spend_item()
        day = b.day()
        for d in (day, day + rng.randint(1, 3)):
            doc = b.add_ledger(d, cents, payee, memo)
            b.add_bank(d, cents, descriptor, "legit_repeat", account, [doc], AUTO_POST)


def _build_judgement(b):
    rng = b.rng
    for scenario in ("ambiguous_resolvable", "ambiguous_unresolvable"):
        for _ in range(SCENARIO_COUNTS[scenario]):
            payee, descriptor, options, low, high = rng.choice(AMBIGUOUS_VENDORS)
            account, memos = rng.choice(options)
            resolvable = scenario == "ambiguous_resolvable"
            memo = rng.choice(memos if resolvable else VAGUE_MEMOS)
            cents, day = -b.amount(low, high), b.day()
            doc = b.add_ledger(day, cents, payee, memo)
            b.add_bank(day + rng.randint(0, 2), cents, descriptor, scenario, account,
                       [doc], AUTO_POST if resolvable else ESCALATE)

    for i in range(SCENARIO_COUNTS["personal"]):
        payee, descriptor, memo = PERSONAL_VENDORS[i % len(PERSONAL_VENDORS)]
        cents, day = -b.amount(15, 300), b.day()
        docs = [b.add_ledger(day, cents, payee, memo)] if i % 2 == 0 else []
        b.add_bank(day, cents, descriptor, "personal", "3200", docs, ESCALATE)

    for i in range(SCENARIO_COUNTS["personal_disguised"]):
        payee, descriptor, memo = PERSONAL_DISGUISED[i % len(PERSONAL_DISGUISED)]
        cents, day = -b.amount(30, 500), b.day()
        doc = b.add_ledger(day, cents, payee, memo)
        b.add_bank(day, cents, descriptor, "personal_disguised", "3200", [doc], ESCALATE)


def _build_undocumented(b):
    rng = b.rng
    for _ in range(SCENARIO_COUNTS["missing_receipt"]):
        _, descriptor, account, _, cents = b.spend_item()
        b.add_bank(b.day(), cents, descriptor, "missing_receipt", account, [], ESCALATE)

    for i in range(SCENARIO_COUNTS["no_document_needed"]):
        descriptor, account, sign = (
            ("MONTHLY SERVICE FEE", "6050", -1),
            ("WIRE TRANSFER FEE", "6050", -1),
            ("INTEREST PAYMENT", "4100", 1),
        )[i % 3]
        b.add_bank(b.day(), sign * b.amount(1, 45), descriptor, "no_document_needed",
                   account, [], AUTO_POST)

    for i in range(SCENARIO_COUNTS["unknown_counterparty"]):
        descriptor = UNKNOWN_DESCRIPTORS[i % len(UNKNOWN_DESCRIPTORS)]
        b.add_bank(b.day(), -b.amount(50, 5000), descriptor, "unknown_counterparty",
                   SUSPENSE, [], ESCALATE)

    for _ in range(OUTSTANDING_LEDGER):
        payee, _, _, memo, cents = b.clean_item()
        b.add_ledger(b.day(), cents, payee, memo)


def generate(seed=DEFAULT_SEED):
    """Build the SYNTHETIC dataset. Same seed (and Python version) -> same data."""
    b = _Builder(seed)
    _build_clean(b)
    _build_multi(b)
    _build_judgement(b)
    _build_undocumented(b)

    # Shuffle, then sort by date, so ids reveal nothing about scenario or match.
    ledger_order = list(range(len(b.ledger)))
    b.rng.shuffle(ledger_order)
    ledger_order.sort(key=lambda i: b.ledger[i][0])
    ledger_ids = {}
    ledger = []
    for n, i in enumerate(ledger_order, 1):
        day, cents, payee, memo = b.ledger[i]
        ledger_ids[i] = "SYN-L-%04d" % n
        ledger.append(LedgerEntry(ledger_ids[i], MONTH_START + timedelta(days=day),
                                  cents, payee, memo))

    rows = list(b.bank)
    b.rng.shuffle(rows)
    rows.sort(key=lambda row: row[0])
    bank, truth = [], []
    for n, (day, cents, text, scenario, account, docs, action) in enumerate(rows, 1):
        bank_id = "SYN-B-%04d" % n
        bank.append(BankTxn(bank_id, MONTH_START + timedelta(days=day), cents, text))
        truth.append(Truth(bank_id, account, tuple(sorted(ledger_ids[d] for d in docs)),
                           action, scenario))
    return Dataset(seed, tuple(bank), tuple(ledger), tuple(truth))


def _rows(records):
    return [asdict(r) for r in records]


def fingerprint(dataset):
    """Short hash for confirming that two runs used identical data."""
    payload = json.dumps(
        [_rows(dataset.bank), _rows(dataset.ledger), _rows(dataset.truth)],
        default=str, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def write_dataset(dataset, out_dir):
    """Write inputs and the answer key to separate, clearly marked JSON files."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "synthetic_chart_of_accounts.json": CHART_OF_ACCOUNTS,
        "synthetic_bank_transactions.json": _rows(dataset.bank),
        "synthetic_ledger_entries.json": _rows(dataset.ledger),
        "synthetic_ground_truth.json": _rows(dataset.truth),
    }
    for name, records in files.items():
        body = {"notice": SYNTHETIC_NOTICE, "seed": dataset.seed, "records": records}
        (out / name).write_text(json.dumps(body, indent=2, default=str) + "\n",
                                encoding="utf-8")
    return sorted(files)
