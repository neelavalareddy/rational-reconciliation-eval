# Sample report: 10-row worked example

> **HAND-DERIVED, NOT PROGRAM OUTPUT.** These numbers were worked out by reading the code against
> the ten rows in `recon_eval/worked_example.py`. They are not results for the 300-row dataset.
> `tests/test_worked_example.py` checks the code against them.
>
> **SYNTHETIC DATA.** Every company, vendor and transaction is fictional.

## Headline (threshold 0.80)

| Metric | Reference | Baseline |
|---|---|---|
| Categorization accuracy | 70.0% (7/10) | 70.0% (7/10) |
| Match precision | 100.0% (8/8) | 100.0% (5/5) |
| Match recall | 100.0% (8/8) | 62.5% (5/8) |
| Match F1 | 100.0% | 76.9% |
| Auto-post error rate | 16.7% (1/6) | 70.0% (7/10) |
| Coverage (auto-posted) | 60.0% (6/10) | 100.0% (10/10) |
| Escalation precision | 75.0% (3/4) | n/a (never escalates) |
| Escalation recall | 100.0% (3/3) | 0.0% (0/3) |

## Row by row

| Row | Case | Reference: account, confidence, action | Reference outcome | Baseline outcome |
|---|---|---|---|---|
| 1 | Exact match | 6100, 0.95, post | right | right |
| 2 | Posted 3 days late | 6500, 0.95, post | right | wrong: no match |
| 3 | One payment, two bills | 6250, 0.94, post | right | wrong: no match |
| 4 | First of two identical charges | 6000, 0.95, post | right | right |
| 5 | Second identical charge, no document | 6000, 0.076, escalate | right to escalate | wrong: should escalate |
| 6 | Ambiguous vendor, vague memo | 6250, 0.50, escalate | right to escalate, account wrong | wrong: account, should escalate |
| 7 | Dental plan caught by an airline rule | 6600, 0.93, post | **wrong: account** | wrong: account |
| 8 | Unknown wire | 9999, 0.04, escalate | right to escalate | wrong: should escalate |
| 9 | Bank fee, no document needed | 6050, 0.97, post | right | right |
| 10 | Documented vendor with no rule | 9999, 0.10, escalate | needless escalation | wrong: account |

## Reference calibration

| Confidence | Items | Mean confidence | Observed safe |
|---|---|---|---|
| 0.0-0.2 | 3 | 7.2% | 0.0% |
| 0.2-0.4 | 0 | n/a | n/a |
| 0.4-0.6 | 1 | 50.0% | 0.0% |
| 0.6-0.8 | 0 | n/a | n/a |
| 0.8-0.9 | 0 | n/a | n/a |
| 0.9-1.0 | 6 | 94.8% | 83.3% |

Expected calibration error: 14.1%.

Both agents have the same categorization accuracy here, but very different auto-post error rates.
The ten rows were chosen to show each case once, so the percentages say nothing about real-world rates.
