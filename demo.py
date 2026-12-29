"""End-to-end demo on SYNTHETIC data. Standard library only, no network.

    python demo.py                    # 300-transaction synthetic month
    python demo.py --worked-example   # the 10-row set in sample_report/
"""

import argparse
import json
from pathlib import Path

from recon_eval.agents import DEFAULT_THRESHOLD
from recon_eval.data import DEFAULT_SEED, generate, write_dataset
from recon_eval.report import build_report, headline_rows, render_markdown
from recon_eval.worked_example import worked_example


def main():
    parser = argparse.ArgumentParser(description="Reconciliation eval on SYNTHETIC data")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--out", default="out", help="output folder (default: out)")
    parser.add_argument("--worked-example", action="store_true",
                        help="use the 10-row hand-checkable set; --seed is ignored")
    args = parser.parse_args()

    dataset = worked_example() if args.worked_example else generate(args.seed)
    report = build_report(dataset, args.threshold)

    out = Path(args.out)
    write_dataset(dataset, out / "dataset")
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render_markdown(report), encoding="utf-8")

    print(report["notice"])
    print("seed=%s fingerprint=%s bank=%d ledger=%d threshold=%.2f" % (
        report["seed"], report["dataset_fingerprint"], report["bank_transactions"],
        report["ledger_entries"], report["threshold"]))
    print()
    print("%-26s %10s %10s" % ("Metric", "Reference", "Baseline"))
    for name, reference, baseline in headline_rows(report):
        print("%-26s %10s %10s" % (name, reference, baseline))
    print()
    print("Wrote %s, %s and %s" % (out / "report.md", out / "report.json", out / "dataset"))


if __name__ == "__main__":
    main()
