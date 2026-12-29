"""Shared record types. Money is signed integer cents (negative = money out)."""

from dataclasses import dataclass
from datetime import date
from typing import Tuple

AUTO_POST = "auto_post"
ESCALATE = "escalate"

SUSPENSE = "9999"

# 25 accounts for a fictional small services company.
CHART_OF_ACCOUNTS = {
    "1000": "Operating Checking",
    "1200": "Accounts Receivable",
    "1500": "Computer Equipment",
    "3200": "Owner's Draw",
    "4000": "Service Revenue",
    "4100": "Interest Income",
    "5000": "Contractors",
    "5100": "Cloud Hosting",
    "6000": "Advertising",
    "6050": "Bank Fees",
    "6100": "Software Subscriptions",
    "6150": "Insurance and Benefits",
    "6200": "Meals",
    "6250": "Office Supplies",
    "6300": "Payroll",
    "6350": "Professional Fees",
    "6400": "Rent",
    "6450": "Repairs and Maintenance",
    "6500": "Shipping",
    "6550": "Telecom",
    "6600": "Travel",
    "6650": "Utilities",
    "6700": "Vehicle and Fuel",
    "6750": "Training",
    SUSPENSE: "Suspense / Needs Review",
}


@dataclass(frozen=True)
class BankTxn:
    id: str
    date: date
    amount_cents: int
    description: str


@dataclass(frozen=True)
class LedgerEntry:
    """A book-side document (bill, receipt, invoice) that is not yet coded."""

    id: str
    date: date
    amount_cents: int
    payee: str
    memo: str


@dataclass(frozen=True)
class Truth:
    """Answer key for one bank transaction. Never passed to an agent."""

    bank_id: str
    account: str
    ledger_ids: Tuple[str, ...]
    action: str
    scenario: str


@dataclass(frozen=True)
class Decision:
    """An agent's output. Confidence means: P(safe to post unattended)."""

    bank_id: str
    account: str
    ledger_ids: Tuple[str, ...]
    action: str
    confidence: float
    reason: str


@dataclass(frozen=True)
class Dataset:
    seed: int
    bank: Tuple[BankTxn, ...]
    ledger: Tuple[LedgerEntry, ...]
    truth: Tuple[Truth, ...]
