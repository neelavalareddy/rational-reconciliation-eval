# Reconciliation eval report (SYNTHETIC DATA)

> SYNTHETIC DATA: every company, vendor, person and transaction here is fictional and machine-generated. Not real financial records.

Seed 20260601, dataset fingerprint `4013e3f5c576ac19`, 300 bank transactions, 300 ledger entries, auto-post threshold 0.80.

## Headline

| Metric | Reference | Baseline |
|---|---|---|
| Categorization accuracy | 86.7% | 79.0% |
| Match precision | 98.5% | 100.0% |
| Match recall | 95.6% | 51.3% |
| Match F1 | 97.0% | 67.8% |
| Auto-post error rate | 6.1% | 61.7% |
| Coverage (auto-posted) | 65.7% | 100.0% |
| Escalation precision | 71.8% | n/a |
| Escalation recall | 93.7% | 0.0% |

## Auto-post errors

One item can have several causes.

| Count | Reference | Baseline |
|---|---|---|
| posted | 197 | 300 |
| wrong | 12 | 185 |
| wrong account | 11 | 63 |
| wrong match | 1 | 115 |
| should have escalated | 5 | 79 |

## Reference calibration

Observed = share that would have been safe to post unattended. Expected calibration error: 11.6%.

| Confidence | Items | Mean confidence | Observed safe |
|---|---|---|---|
| 0.0-0.2 | 24 | 6.0% | 0.0% |
| 0.2-0.4 | 34 | 33.0% | 0.0% |
| 0.4-0.6 | 35 | 52.0% | 11.4% |
| 0.6-0.8 | 10 | 63.6% | 100.0% |
| 0.8-0.9 | 21 | 86.2% | 100.0% |
| 0.9-1.0 | 176 | 94.0% | 93.2% |

## Reference threshold sweep

| Threshold | Coverage | Auto-post error rate | Escalation recall |
|---|---|---|---|
| 0.50 | 80.7% | 17.8% | 67.1% |
| 0.60 | 69.0% | 5.8% | 93.7% |
| 0.70 | 66.7% | 6.0% | 93.7% |
| 0.80 | 65.7% | 6.1% | 93.7% |
| 0.90 | 58.7% | 6.8% | 93.7% |
| 0.94 | 41.0% | 3.3% | 97.5% |
| 0.96 | 6.0% | 0.0% | 100.0% |

## Reference by scenario

| Scenario | Items | Category acc. | Match recall | Auto-posted | Wrong auto-posts | Escalated |
|---|---|---|---|---|---|---|
| ambiguous_resolvable | 16 | 100.0% | 100.0% | 12 | 0 | 4 |
| ambiguous_unresolvable | 14 | 64.3% | 100.0% | 0 | 0 | 14 |
| amount_jitter | 25 | 96.0% | 100.0% | 23 | 0 | 2 |
| amount_mismatch | 8 | 87.5% | 75.0% | 0 | 0 | 8 |
| date_jitter | 45 | 86.7% | 100.0% | 37 | 2 | 8 |
| duplicate_charge | 10 | 80.0% | n/a | 1 | 1 | 9 |
| duplicate_original | 10 | 80.0% | 100.0% | 9 | 1 | 1 |
| exact | 93 | 90.3% | 100.0% | 84 | 2 | 9 |
| installment | 8 | 50.0% | 0.0% | 0 | 0 | 8 |
| legit_repeat | 12 | 100.0% | 100.0% | 12 | 0 | 0 |
| missing_receipt | 10 | 100.0% | n/a | 0 | 0 | 10 |
| no_document_needed | 8 | 100.0% | n/a | 8 | 0 | 0 |
| personal | 14 | 78.6% | 100.0% | 0 | 0 | 14 |
| personal_disguised | 5 | 20.0% | 100.0% | 4 | 4 | 1 |
| split_batch | 12 | 75.0% | 93.3% | 7 | 2 | 5 |
| unknown_counterparty | 10 | 100.0% | n/a | 0 | 0 | 10 |

## Reference by true account

| Account | Items | Category acc. | Match recall | Auto-posted | Wrong auto-posts | Escalated |
|---|---|---|---|---|---|---|
| 1500 Computer Equipment | 3 | 66.7% | 100.0% | 2 | 0 | 1 |
| 3200 Owner's Draw | 19 | 63.2% | 100.0% | 4 | 4 | 15 |
| 4000 Service Revenue | 17 | 100.0% | 100.0% | 16 | 0 | 1 |
| 4100 Interest Income | 2 | 100.0% | n/a | 2 | 0 | 0 |
| 5000 Contractors | 7 | 100.0% | 100.0% | 4 | 0 | 3 |
| 5100 Cloud Hosting | 24 | 91.7% | 91.7% | 21 | 1 | 3 |
| 6000 Advertising | 18 | 50.0% | 76.5% | 6 | 0 | 12 |
| 6050 Bank Fees | 6 | 100.0% | n/a | 6 | 0 | 0 |
| 6100 Software Subscriptions | 21 | 100.0% | 100.0% | 15 | 0 | 6 |
| 6150 Insurance and Benefits | 12 | 58.3% | 100.0% | 12 | 5 | 0 |
| 6200 Meals | 25 | 92.0% | 92.0% | 21 | 0 | 4 |
| 6250 Office Supplies | 30 | 90.0% | 96.3% | 14 | 0 | 16 |
| 6300 Payroll | 5 | 100.0% | 100.0% | 5 | 0 | 0 |
| 6350 Professional Fees | 9 | 44.4% | 100.0% | 2 | 0 | 7 |
| 6400 Rent | 5 | 100.0% | 100.0% | 5 | 0 | 0 |
| 6500 Shipping | 21 | 100.0% | 100.0% | 19 | 0 | 2 |
| 6550 Telecom | 8 | 100.0% | 83.3% | 5 | 0 | 3 |
| 6600 Travel | 22 | 100.0% | 100.0% | 16 | 0 | 6 |
| 6650 Utilities | 15 | 100.0% | 100.0% | 13 | 0 | 2 |
| 6700 Vehicle and Fuel | 13 | 53.8% | 84.6% | 8 | 2 | 5 |
| 6750 Training | 8 | 100.0% | 100.0% | 1 | 0 | 7 |
| 9999 Suspense / Needs Review | 10 | 100.0% | n/a | 0 | 0 | 10 |

## Baseline by scenario

| Scenario | Items | Category acc. | Match recall | Auto-posted | Wrong auto-posts | Escalated |
|---|---|---|---|---|---|---|
| ambiguous_resolvable | 16 | 50.0% | 43.8% | 16 | 13 | 0 |
| ambiguous_unresolvable | 14 | 64.3% | 42.9% | 14 | 14 | 0 |
| amount_jitter | 25 | 96.0% | 0.0% | 25 | 25 | 0 |
| amount_mismatch | 8 | 87.5% | 0.0% | 8 | 8 | 0 |
| date_jitter | 45 | 84.4% | 0.0% | 45 | 45 | 0 |
| duplicate_charge | 10 | 80.0% | n/a | 10 | 10 | 0 |
| duplicate_original | 10 | 80.0% | 100.0% | 10 | 2 | 0 |
| exact | 93 | 90.3% | 100.0% | 93 | 9 | 0 |
| installment | 8 | 50.0% | 0.0% | 8 | 8 | 0 |
| legit_repeat | 12 | 100.0% | 100.0% | 12 | 0 | 0 |
| missing_receipt | 10 | 100.0% | n/a | 10 | 10 | 0 |
| no_document_needed | 8 | 100.0% | n/a | 8 | 0 | 0 |
| personal | 14 | 0.0% | 100.0% | 14 | 14 | 0 |
| personal_disguised | 5 | 0.0% | 100.0% | 5 | 5 | 0 |
| split_batch | 12 | 58.3% | 0.0% | 12 | 12 | 0 |
| unknown_counterparty | 10 | 100.0% | n/a | 10 | 10 | 0 |
