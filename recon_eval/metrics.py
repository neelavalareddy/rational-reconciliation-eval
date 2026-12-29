"""Metric math. A ratio with a zero denominator is None ("n/a"), never 0 or 1."""

from .models import AUTO_POST, CHART_OF_ACCOUNTS, ESCALATE

BUCKET_EDGES = (0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def f1_score(precision, recall):
    if precision is None or recall is None:
        return None
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def is_safe_post(decision, truth):
    """Would posting this decision unattended have been right?"""
    return (truth.action == AUTO_POST
            and decision.account == truth.account
            and set(decision.ledger_ids) == set(truth.ledger_ids))


def pair_up(decisions, truths):
    """Join on bank id; every transaction must be decided exactly once."""
    by_id = {d.bank_id: d for d in decisions}
    if len(by_id) != len(decisions):
        raise ValueError("agent returned more than one decision for a transaction")
    if set(by_id) != {t.bank_id for t in truths}:
        raise ValueError("decisions do not cover exactly the labelled transactions")
    return [(by_id[t.bank_id], t) for t in truths]


def match_metrics(pairs):
    """Precision/recall/F1 over individual bank-to-ledger links."""
    predicted = {(d.bank_id, i) for d, _ in pairs for i in d.ledger_ids}
    actual = {(t.bank_id, i) for _, t in pairs for i in t.ledger_ids}
    hits = len(predicted & actual)
    precision, recall = ratio(hits, len(predicted)), ratio(hits, len(actual))
    return {"precision": precision, "recall": recall, "f1": f1_score(precision, recall),
            "correct_links": hits, "predicted_links": len(predicted),
            "true_links": len(actual)}


def auto_post_metrics(pairs):
    """Coverage and the trust metric. Error causes can overlap on one item."""
    posted = [(d, t) for d, t in pairs if d.action == AUTO_POST]
    wrong = sum(not is_safe_post(d, t) for d, t in posted)
    return {
        "coverage": ratio(len(posted), len(pairs)),
        "error_rate": ratio(wrong, len(posted)),
        "posted": len(posted),
        "wrong": wrong,
        "wrong_account": sum(d.account != t.account for d, t in posted),
        "wrong_match": sum(set(d.ledger_ids) != set(t.ledger_ids) for d, t in posted),
        "should_have_escalated": sum(t.action == ESCALATE for _, t in posted),
    }


def escalation_metrics(pairs):
    """Escalate is the positive class."""
    escalated = sum(d.action == ESCALATE for d, _ in pairs)
    needed = sum(t.action == ESCALATE for _, t in pairs)
    hits = sum(d.action == t.action == ESCALATE for d, t in pairs)
    precision, recall = ratio(hits, escalated), ratio(hits, needed)
    return {"precision": precision, "recall": recall, "f1": f1_score(precision, recall),
            "escalated": escalated, "should_escalate": needed, "correct": hits}


def calibration(pairs):
    """Stated confidence versus observed share that was safe to post."""
    buckets, weighted_gap = [], 0.0
    for low, high in zip(BUCKET_EDGES, BUCKET_EDGES[1:]):
        last = high == BUCKET_EDGES[-1]
        members = [(d, t) for d, t in pairs
                   if low <= d.confidence and (d.confidence < high or last)]
        mean = ratio(sum(d.confidence for d, _ in members), len(members))
        observed = ratio(sum(is_safe_post(d, t) for d, t in members), len(members))
        if members:
            weighted_gap += len(members) * abs(mean - observed)
        buckets.append({"low": low, "high": high, "count": len(members),
                        "mean_confidence": mean, "observed_safe": observed})
    return {"buckets": buckets,
            "expected_calibration_error": ratio(weighted_gap, len(pairs))}


def breakdown(pairs, key):
    """Group results by key(truth), e.g. true account or scenario."""
    groups = {}
    for d, t in pairs:
        groups.setdefault(key(t), []).append((d, t))
    table = {}
    for name in sorted(groups):
        members = groups[name]
        post = auto_post_metrics(members)
        table[name] = {
            "count": len(members),
            "categorization_accuracy": ratio(
                sum(d.account == t.account for d, t in members), len(members)),
            "match_recall": match_metrics(members)["recall"],
            "auto_posted": post["posted"],
            "wrong_auto_posts": post["wrong"],
            "escalated": len(members) - post["posted"],
        }
    return table


def evaluate(decisions, truths):
    pairs = pair_up(decisions, truths)
    return {
        "transactions": len(pairs),
        "categorization_accuracy": ratio(
            sum(d.account == t.account for d, t in pairs), len(pairs)),
        "matching": match_metrics(pairs),
        "auto_post": auto_post_metrics(pairs),
        "escalation": escalation_metrics(pairs),
        "calibration": calibration(pairs),
        "by_account": breakdown(
            pairs, lambda t: "%s %s" % (t.account, CHART_OF_ACCOUNTS[t.account])),
        "by_scenario": breakdown(pairs, lambda t: t.scenario),
    }
