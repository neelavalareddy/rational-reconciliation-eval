# rational-reconciliation-eval

An offline eval harness for AI bookkeeping. It asks three questions about an agent that reconciles
bank transactions: when does it post on its own, when does it hand off to a person, and how often
is an unattended post wrong?

**All data is synthetic.** Every company, vendor and transaction is fictional and generated from a
seed. This is an independent prototype. It is not affiliated with or endorsed by Rational, and it
does not measure Rational's product.

> **Status: not yet run.** This package was written in an environment that could not execute code.
> No test or demo result has been observed. The only numbers included are in `sample_report/`; they
> were derived by hand for a 10-row example and are labelled that way.

## Run it

Python 3.8 or later, no packages to install, no network. From this folder:

```
python -m unittest discover -s tests -t . -v
python demo.py
python demo.py --worked-example --out out_worked
```

The demo prints headline numbers and writes `report.md`, `report.json` and the dataset to `out/`.
Use `--seed` and `--threshold` to vary the run.

## What is in the data

One month for a fictional services company: 25 accounts, 300 bank transactions and 300 ledger
documents. The answer key gives each bank transaction a correct account, its matching documents (or
none), and a correct action.

| Scenario | Bank rows | Correct action |
|---|---|---|
| Exact match | 93 | post |
| Posted 1-5 days late | 45 | post |
| Amount off by under 2% | 25 | post |
| One payment covering 2-3 documents | 12 | post |
| One document paid in two parts | 8 | escalate |
| Charged twice, one document | 10 + 10 | post the first, escalate the second |
| Same charge twice, both documented | 12 | post |
| Ambiguous vendor, telling memo | 16 | post |
| Ambiguous vendor, vague memo | 14 | escalate |
| Personal spending | 14 | escalate |
| Personal spending at a business-looking vendor | 5 | escalate |
| Missing receipt | 10 | escalate |
| Amount off by 5-15% | 8 | escalate |
| Bank fee or interest | 8 | post |
| Unknown counterparty | 10 | escalate |

Another 31 ledger documents have no bank transaction and act as decoys.

## The two agents

- **Reference:** vendor rules with confidence scores, memo evidence, fuzzy amount and date matching,
  split-payment search and duplicate detection. It escalates below a confidence threshold (0.80 by
  default). It always escalates a missing document, a likely duplicate, or an amount off by more
  than 2%.
- **Baseline:** exact amount and date, vendor keyword only, never escalates.

Neither sees the answer key, and neither calls an LLM. To evaluate another agent, write a function
that takes `(bank, ledger)` and returns one `Decision` per bank transaction, then pass the result to
`recon_eval.metrics.evaluate`.

## Metrics

- **Auto-post error rate** is the trust metric: wrong auto-posts divided by all auto-posts. A post is
  wrong if the account is wrong, the matched documents are wrong, or it should have been escalated.
- **Coverage** is the share posted without a person. Read it alongside the error rate, because an
  agent can look safe by escalating everything.
- **Escalation precision and recall** treat "escalate" as the positive class.
- **Match precision, recall and F1** count individual bank-to-document links.
- **Calibration** compares stated confidence with the share that was safe to post.
- Results are also broken down by account and by scenario, with a threshold sweep.

A ratio with nothing in the denominator is reported as `n/a`.

## Findings

There are no measured findings until someone runs the demo. The design does illustrate these points,
and the hand-derived example shows the first two:

1. **Categorization accuracy can hide risk.** In the 10-row example both agents score 70%, but their
   auto-post error rates are 16.7% and 70%.
2. **A threshold does not catch confident mistakes.** A broad `MERIDIAN` airline rule also catches a
   dental plan at 0.93 confidence. Only labelled outcomes reveal that.
3. **Some errors need context the transaction lacks.** A birthday dinner at a regular client-lunch
   spot looks like a business meal to these rules.

## Limitations

- The same author wrote the data, the labels and the agents. Some failures were planted on purpose,
  so the scores describe this test set and do not predict performance on real books.
- Scenario proportions are design choices, not estimates of how often these cases really occur.
- The labels follow a simple policy (for example, the 2% tolerance). They are not accounting advice,
  and no accountant has reviewed them.
- The reference agent cannot link one document to two payments. It should escalate those rows, but
  it loses match recall on them.
- Confidence scores were set by hand and not fitted, so miscalibration is expected.
- It covers one month, one currency and one bank account, with no tax, accruals or month-end close.
- The same seed should give the same data on a given Python version. The report prints a dataset
  fingerprint so two runs can be compared.
