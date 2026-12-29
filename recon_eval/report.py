"""Run both agents and render the results as JSON-ready data and Markdown."""

from . import SYNTHETIC_NOTICE
from .agents import DEFAULT_THRESHOLD, baseline_agent, reference_agent
from .data import fingerprint
from .metrics import evaluate

SWEEP_THRESHOLDS = (0.50, 0.60, 0.70, 0.80, 0.90, 0.94, 0.96)

HEADLINES = [
    ("Categorization accuracy", lambda r: r["categorization_accuracy"]),
    ("Match precision", lambda r: r["matching"]["precision"]),
    ("Match recall", lambda r: r["matching"]["recall"]),
    ("Match F1", lambda r: r["matching"]["f1"]),
    ("Auto-post error rate", lambda r: r["auto_post"]["error_rate"]),
    ("Coverage (auto-posted)", lambda r: r["auto_post"]["coverage"]),
    ("Escalation precision", lambda r: r["escalation"]["precision"]),
    ("Escalation recall", lambda r: r["escalation"]["recall"]),
]


def percent(value):
    return "n/a" if value is None else "%.1f%%" % (100 * value)


def build_report(dataset, threshold=DEFAULT_THRESHOLD):
    sweep = []
    for t in SWEEP_THRESHOLDS:
        result = evaluate(reference_agent(dataset.bank, dataset.ledger, t), dataset.truth)
        sweep.append({"threshold": t,
                      "coverage": result["auto_post"]["coverage"],
                      "auto_post_error_rate": result["auto_post"]["error_rate"],
                      "escalation_recall": result["escalation"]["recall"]})
    return {
        "notice": SYNTHETIC_NOTICE,
        "provenance": "computed by recon_eval",
        "seed": dataset.seed,
        "dataset_fingerprint": fingerprint(dataset),
        "bank_transactions": len(dataset.bank),
        "ledger_entries": len(dataset.ledger),
        "threshold": threshold,
        "reference": evaluate(
            reference_agent(dataset.bank, dataset.ledger, threshold), dataset.truth),
        "baseline": evaluate(baseline_agent(dataset.bank, dataset.ledger), dataset.truth),
        "threshold_sweep": sweep,
    }


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def headline_rows(report):
    return [(name, percent(get(report["reference"])), percent(get(report["baseline"])))
            for name, get in HEADLINES]


def _breakdown_table(label, table):
    return _table(
        (label, "Items", "Category acc.", "Match recall", "Auto-posted",
         "Wrong auto-posts", "Escalated"),
        [(name, r["count"], percent(r["categorization_accuracy"]),
          percent(r["match_recall"]), r["auto_posted"], r["wrong_auto_posts"],
          r["escalated"]) for name, r in table.items()])


def render_markdown(report):
    ref, base = report["reference"], report["baseline"]
    causes = ("posted", "wrong", "wrong_account", "wrong_match", "should_have_escalated")
    sections = [
        "# Reconciliation eval report (SYNTHETIC DATA)",
        "> " + report["notice"],
        "Seed %s, dataset fingerprint `%s`, %d bank transactions, %d ledger entries, "
        "auto-post threshold %.2f." % (
            report["seed"], report["dataset_fingerprint"], report["bank_transactions"],
            report["ledger_entries"], report["threshold"]),
        "## Headline",
        _table(("Metric", "Reference", "Baseline"), headline_rows(report)),
        "## Auto-post errors",
        "One item can have several causes.",
        _table(("Count", "Reference", "Baseline"),
               [(c.replace("_", " "), ref["auto_post"][c], base["auto_post"][c])
                for c in causes]),
        "## Reference calibration",
        "Observed = share that would have been safe to post unattended. "
        "Expected calibration error: %s." % percent(
            ref["calibration"]["expected_calibration_error"]),
        _table(("Confidence", "Items", "Mean confidence", "Observed safe"),
               [("%.1f-%.1f" % (b["low"], b["high"]), b["count"],
                 percent(b["mean_confidence"]), percent(b["observed_safe"]))
                for b in ref["calibration"]["buckets"]]),
        "## Reference threshold sweep",
        _table(("Threshold", "Coverage", "Auto-post error rate", "Escalation recall"),
               [("%.2f" % s["threshold"], percent(s["coverage"]),
                 percent(s["auto_post_error_rate"]), percent(s["escalation_recall"]))
                for s in report["threshold_sweep"]]),
        "## Reference by scenario",
        _breakdown_table("Scenario", ref["by_scenario"]),
        "## Reference by true account",
        _breakdown_table("Account", ref["by_account"]),
        "## Baseline by scenario",
        _breakdown_table("Scenario", base["by_scenario"]),
    ]
    return "\n\n".join(sections) + "\n"
