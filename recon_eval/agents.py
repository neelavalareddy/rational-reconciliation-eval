"""Two deterministic agents: a reference agent and a naive baseline.

Agents see only bank transactions and ledger entries, never the answer key.
There are no LLM or network calls. To evaluate another system, write a function
with the same signature: (bank, ledger) -> list of Decision.
"""

import re
from dataclasses import dataclass
from itertools import combinations
from typing import Tuple

from .models import AUTO_POST, ESCALATE, SUSPENSE, Decision

DEFAULT_THRESHOLD = 0.80
AMOUNT_TOLERANCE = 0.02   # differences above this always escalate
CANDIDATE_LIMIT = 0.20    # differences above this are not a match at all
MAX_DAY_GAP = 7
MIN_MATCH_SCORE = 0.60
DUPLICATE_WINDOW_DAYS = 3
SPLIT_SCORE = 0.90
MAX_SPLIT_PARTS = 3
MAX_SPLIT_POOL = 12

NO_DOCUMENT_ACCOUNTS = {"6050", "4100"}  # bank fees, interest

NOISE_WORDS = {"POS", "ACH", "SQ", "INC", "LLC", "CO", "US", "PMT"}
ALIASES = {"CLD": "CLOUD", "SVC": "SERVICES", "MKTPLACE": "MARKETPLACE",
           "WHSE": "WAREHOUSE", "ACCTG": "ACCOUNTING"}

# First hit wins. Prefix-style vendor rules are how real rule tables misfire:
# MERIDIAN also catches a dental plan, VOLTGRID also catches vehicle charging.
VENDOR_RULES = [
    ("NORTHWIND", "5100", 0.95),
    ("STACKFORGE", "5100", 0.95),
    ("TASKLOOM", "6100", 0.95),
    ("PIXELKILN", "6100", 0.95),
    ("LEDGERLEAF", "6100", 0.95),
    ("ADSPARK", "6000", 0.95),
    ("BRIGHTBOARD", "6000", 0.92),
    ("MERIDIAN", "6600", 0.93),
    ("STAYLOFT", "6600", 0.93),
    ("RAILHOP", "6600", 0.92),
    ("PARCELFOX", "6500", 0.95),
    ("FERROPOST", "6500", 0.93),
    ("VOLTGRID", "6650", 0.95),
    ("CLEARBROOK", "6650", 0.94),
    ("TELLWAVE", "6550", 0.95),
    ("FIBERLANE", "6550", 0.95),
    ("PAPERTRAIL", "6250", 0.94),
    ("DESKMART", "6250", 0.94),
    ("SHIELDPOINT", "6150", 0.95),
    ("PAYROLLA", "6300", 0.96),
    ("HARTWELL", "6350", 0.93),
    ("KEYSTONE PROPERTY", "6400", 0.96),
    ("FUELSTOP", "6700", 0.94),
    ("SKILLHARBOR", "6750", 0.93),
    ("GOLDEN SPOON", "6200", 0.92),
    ("CORNER CAFE", "6200", 0.92),
    ("CUSTOMER", "4000", 0.94),
    ("FEE", "6050", 0.97),
    ("INTEREST", "4100", 0.97),
]

GENERIC_KEYWORDS = [
    ("CAFE|GRILL|KITCHEN|BISTRO", "6200"),
    ("FREIGHT|COURIER", "6500"),
    ("HOTEL|AIRLINES", "6600"),
    ("CONSULTING", "5000"),
    ("LEGAL|LAW", "6350"),
    ("PLUMBING|REPAIR", "6450"),
    ("INSURANCE", "6150"),
    ("SOFTWARE", "6100"),
    ("PRINTING|SUPPLIES", "6250"),
]
MEMO_KEYWORDS = GENERIC_KEYWORDS + [
    ("LUNCH|DINNER|BREAKFAST", "6200"),
    ("SHIPPING|POSTAGE", "6500"),
    ("CONTRACTOR", "5000"),
    ("RENT", "6400"),
    ("CAMPAIGN", "6000"),
    ("FLIGHT|FLIGHTS", "6600"),
]

# vendor pattern -> (default account, memo hints that settle the question)
AMBIGUOUS_RULES = [
    ("BAZAARLY", "6250", [("LAPTOP|MONITOR|KEYBOARD", "1500"), ("PAPER|PENS", "6250")]),
    ("OMNIRIDE", "6600", [("AIRPORT|TRIP", "6600"), ("LUNCH|DINNER|MEAL", "6200")]),
    ("CLOUDBERRY", "6100", [("COMPUTE|STORAGE", "5100"), ("SEATS|LICENSES", "6100")]),
    ("COSTWELL", "6250", [("SNACKS", "6200"), ("SUPPLIES", "6250")]),
]

PERSONAL_CUES = "PET|DAYCARE|SPA|GYM|FAMILY|PERSONAL|HOME"


@dataclass(frozen=True)
class Match:
    ledger_ids: Tuple[str, ...]
    score: float
    amount_gap: float  # relative difference between bank and document amounts


# --- text helpers ---------------------------------------------------------

def tokens(text):
    """Uppercase words without reference numbers or processor noise."""
    words = re.findall(r"[A-Z0-9]+", text.upper())
    return tuple(ALIASES.get(w, w) for w in words
                 if w not in NOISE_WORDS and not any(c.isdigit() for c in w))


def normalize(text):
    return " ".join(tokens(text))


def _has(pattern, text):
    return re.search(r"\b(?:%s)\b" % pattern, text) is not None


def _first_hit(table, text):
    for pattern, account in table:
        if _has(pattern, text):
            return account
    return None


def name_similarity(description, payee):
    """Share of the payee's words that appear in the bank description."""
    wanted = set(tokens(payee))
    return len(wanted & set(tokens(description))) / len(wanted) if wanted else 0.0


# --- matching -------------------------------------------------------------

def _same_direction(a, b):
    return (a < 0) == (b < 0)


def amount_gap(bank_cents, ledger_cents):
    return abs(bank_cents - ledger_cents) / max(abs(ledger_cents), 1)


def match_score(txn, entry):
    """Score one bank/ledger pair in 0..1, or None if it is not a candidate."""
    if not _same_direction(txn.amount_cents, entry.amount_cents):
        return None
    gap = amount_gap(txn.amount_cents, entry.amount_cents)
    days = abs((txn.date - entry.date).days)
    if gap > CANDIDATE_LIMIT or days > MAX_DAY_GAP:
        return None
    name = name_similarity(txn.description, entry.payee)
    if gap > 0 and name < 0.5:
        return None  # an inexact amount needs vendor evidence
    if gap == 0:
        amount = 1.0
    elif gap <= AMOUNT_TOLERANCE:
        amount = 0.9
    else:
        amount = 0.6 - 2 * gap
    score = 0.55 * amount + 0.15 * (1 - days / 10) + 0.30 * name
    return score if score >= MIN_MATCH_SCORE else None


def _assign_pairs(bank, ledger, matches, used, max_gap):
    """Greedy one-to-one assignment, best score first, with stable tie-breaks."""
    candidates = []
    for txn in bank:
        if txn.id in matches:
            continue
        for entry in ledger:
            if entry.id in used:
                continue
            gap = amount_gap(txn.amount_cents, entry.amount_cents)
            if gap > max_gap:
                continue
            score = match_score(txn, entry)
            if score is not None:
                candidates.append((-score, txn.id, entry.id, gap))
    for neg_score, bank_id, ledger_id, gap in sorted(candidates):
        if bank_id not in matches and ledger_id not in used:
            matches[bank_id] = Match((ledger_id,), -neg_score, gap)
            used.add(ledger_id)


def find_split(txn, ledger, used):
    """Find 2-3 unused documents from this vendor that sum exactly to txn."""
    pool = [e for e in ledger
            if e.id not in used
            and _same_direction(txn.amount_cents, e.amount_cents)
            and abs(e.amount_cents) < abs(txn.amount_cents)
            and abs((txn.date - e.date).days) <= MAX_DAY_GAP
            and name_similarity(txn.description, e.payee) >= 0.5][:MAX_SPLIT_POOL]
    for size in range(2, MAX_SPLIT_PARTS + 1):
        for combo in combinations(pool, size):
            if sum(e.amount_cents for e in combo) == txn.amount_cents:
                return tuple(sorted(e.id for e in combo))
    return None


def match_transactions(bank, ledger):
    """Close one-to-one matches, then splits, then weak one-to-one matches."""
    matches, used = {}, set()
    _assign_pairs(bank, ledger, matches, used, AMOUNT_TOLERANCE)
    for txn in bank:
        if txn.id not in matches:
            ids = find_split(txn, ledger, used)
            if ids:
                matches[txn.id] = Match(ids, SPLIT_SCORE, 0.0)
                used.update(ids)
    _assign_pairs(bank, ledger, matches, used, CANDIDATE_LIMIT)
    return matches


def find_duplicates(bank, matched_ids):
    """Bank ids that repeat a nearby same-vendor, same-amount charge.

    If both charges have their own document they are a legitimate repeat. If one
    does, the other is flagged. If neither does, the later one is flagged.
    """
    groups = {}
    for txn in bank:
        groups.setdefault((normalize(txn.description), txn.amount_cents), []).append(txn)
    flagged = set()
    for group in groups.values():
        group.sort(key=lambda t: (t.date, t.id))
        for earlier, later in zip(group, group[1:]):
            if (later.date - earlier.date).days > DUPLICATE_WINDOW_DAYS:
                continue
            if later.id not in matched_ids:
                flagged.add(later.id)
            elif earlier.id not in matched_ids:
                flagged.add(earlier.id)
    return flagged


# --- categorization -------------------------------------------------------

def categorize(txn, documents):
    """Return (account, confidence, reason) from vendor and memo text."""
    text = normalize(txn.description)
    memo = normalize(" ".join(d.memo for d in documents))

    if _has(PERSONAL_CUES, text + " " + memo):
        return "3200", 0.55, "personal_cue"

    for pattern, default, hints in AMBIGUOUS_RULES:
        if _has(pattern, text):
            hinted = _first_hit(hints, memo)
            if hinted:
                return hinted, 0.90, "ambiguous_vendor_resolved_by_memo"
            return default, 0.50, "ambiguous_vendor"

    memo_account = _first_hit(MEMO_KEYWORDS, memo)
    for pattern, account, confidence in VENDOR_RULES:
        if _has(pattern, text):
            if memo_account and memo_account != account:
                return account, 0.60, "vendor_and_memo_disagree"
            return account, confidence, "vendor_rule"

    generic = _first_hit(GENERIC_KEYWORDS, text)
    if generic and generic == memo_account:
        return generic, 0.86, "keyword_and_memo_agree"
    if generic and memo_account:
        return generic, 0.50, "keyword_and_memo_disagree"
    if generic:
        return generic, 0.70, "keyword_only"
    if memo_account:
        return memo_account, 0.72, "memo_only"
    return SUSPENSE, 0.10, "unknown_vendor"


# --- agents ---------------------------------------------------------------

def reference_agent(bank, ledger, threshold=DEFAULT_THRESHOLD):
    """Rules + fuzzy matching; escalates on hard blockers or low confidence."""
    entries = {e.id: e for e in ledger}
    matches = match_transactions(bank, ledger)
    duplicates = find_duplicates(bank, matches)
    decisions = []
    for txn in bank:
        match = matches.get(txn.id)
        ids = match.ledger_ids if match else ()
        account, confidence, reason = categorize(txn, [entries[i] for i in ids])
        blockers = []
        if txn.id in duplicates:
            blockers.append("possible_duplicate")
            confidence *= 0.2
        if match is None:
            if account not in NO_DOCUMENT_ACCOUNTS:
                blockers.append("no_supporting_document")
                confidence *= 0.4
        else:
            confidence *= min(1.0, match.score + 0.10)
            if match.amount_gap > AMOUNT_TOLERANCE:
                blockers.append("amount_mismatch")
                confidence *= 0.5
        confidence = round(confidence, 4)
        escalate = bool(blockers) or confidence < threshold
        decisions.append(Decision(txn.id, account, ids,
                                  ESCALATE if escalate else AUTO_POST,
                                  confidence, "+".join([reason] + blockers)))
    return decisions


def baseline_agent(bank, ledger):
    """Exact amount + exact date, vendor keyword only, never escalates."""
    vendor_table = [(p, a) for p, a, _ in VENDOR_RULES]
    vendor_table += [(p, default) for p, default, _ in AMBIGUOUS_RULES]
    vendor_table += GENERIC_KEYWORDS
    used, decisions = set(), []
    for txn in bank:
        ids = ()
        for entry in ledger:
            if (entry.id not in used and entry.amount_cents == txn.amount_cents
                    and entry.date == txn.date):
                ids = (entry.id,)
                used.add(entry.id)
                break
        account = _first_hit(vendor_table, normalize(txn.description)) or SUSPENSE
        decisions.append(Decision(txn.id, account, ids, AUTO_POST, 1.0, "baseline"))
    return decisions
