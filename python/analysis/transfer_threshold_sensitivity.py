"""
HERA ◆ Donor Reserve Threshold Sensitivity Analysis

Tests donor reserve thresholds of 20, 25, and 30 units.
Uses the controlled simulation functions and event-specific
random streams from compare_transfer_policies.py.

This is synthetic experimentation, not clinical validation.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

import python.data.generate_dataset as generator
from python.analysis import compare_transfer_policies as experiment


THRESHOLDS = [20, 25, 30]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "dashboard"
    / "transfer_threshold_sensitivity"
)
DOCS_DIR = PROJECT_ROOT / "docs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD
    summaries = []

    try:
        for threshold in THRESHOLDS:
            print(f"\nTesting donor reserve: {threshold} units")

            # The transfer function reads this module-level setting.
            generator.TRANSFER_SURPLUS_THRESHOLD = threshold

            df = experiment.simulate("shortage_prioritized")
            experiment.validate_results(
                df,
                f"reserve_{threshold}",
            )

            filename = f"reserve_{threshold}.csv"
            output_path = OUTPUT_DIR / filename
            df.to_csv(output_path, index=False)

            summary = experiment.summarize(
                df,
                f"reserve_{threshold}",
            )
            summary["donor_reserve_threshold"] = threshold
            summaries.append(summary)

            print(
                f"  Unfulfilled demand: "
                f"{summary['unfulfilled_demand']:,}"
            )
            print(
                f"  Fulfillment rate: "
                f"{summary['fulfillment_rate_pct']:.4f}%"
            )
            print(
                f"  Expired units: "
                f"{summary['expired_units']:,}"
            )
            print(
                f"  Transfer volume: "
                f"{summary['transfer_in']:,}"
            )
            print(
                f"  Stockout records: "
                f"{summary['stockout_records']:,}"
            )
            print(f"  Saved: {output_path}")

    finally:
        # Never leave the imported generator with a modified setting.
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold

    results = pd.DataFrame(summaries).sort_values(
        "donor_reserve_threshold"
    )

    summary_path = OUTPUT_DIR / "sensitivity_summary.csv"
    results.to_csv(summary_path, index=False)

    # Include changes relative to the current 20-unit reserve.
    baseline = results.loc[
        results["donor_reserve_threshold"] == 20
    ].iloc[0]

    report = [
        "# HERA Donor Reserve Threshold Sensitivity Analysis",
        "",
        "## Purpose",
        "",
        "Evaluate how the donor reserve threshold affects the current "
        "shortage-prioritized transfer policy under controlled "
        "synthetic simulation inputs.",
        "",
        "## Experimental settings",
        "",
        "- Donor reserve thresholds: 20, 25, and 30 units.",
        "- Recipient threshold and prioritization remain unchanged.",
        "- All settings use the same initial inventory and aligned "
        "event-specific random streams.",
        "- Inventory and replenishment evolve independently under each "
        "policy setting.",
        "- All three simulations must pass inventory and transfer checks.",
        "",
        "## Results",
        "",
        results.to_markdown(index=False),
        "",
        "## Difference from the 20-unit reserve",
        "",
    ]

    for _, row in results.iterrows():
        threshold = int(row["donor_reserve_threshold"])
        if threshold == 20:
            continue

        report.append(f"### {threshold}-unit reserve")
        report.append("")
        for label, column in [
            ("Unfulfilled demand", "unfulfilled_demand"),
            ("Expired units", "expired_units"),
            ("Units transfused", "transfused"),
            ("Units transferred", "transfer_in"),
            ("Stockout records", "stockout_records"),
            ("Ending inventory", "ending_inventory"),
        ]:
            difference = int(row[column] - baseline[column])
            report.append(f"- {label}: {difference:+,}")
        report.append("")

    report.extend([
        "## Interpretation",
        "",
        "A higher reserve can reduce donor depletion but may also "
        "reduce transfers available to shortage hospitals. The best "
        "setting should be judged by unmet demand, expiry, stockouts, "
        "and transfer volume together—not transfer volume alone.",
        "",
        "These values are simulation parameters, not clinical guidance. "
        "Results do not establish real-world clinical effectiveness. "
        "Expiry remains an aggregate approximation.",
        "",
        "## Output files",
        "",
        "- `dashboard/transfer_threshold_sensitivity/reserve_20.csv`",
        "- `dashboard/transfer_threshold_sensitivity/reserve_25.csv`",
        "- `dashboard/transfer_threshold_sensitivity/reserve_30.csv`",
        "- `dashboard/transfer_threshold_sensitivity/sensitivity_summary.csv`",
        "- `docs/transfer_threshold_sensitivity.md`",
        "",
    ])

    report_path = DOCS_DIR / "transfer_threshold_sensitivity.md"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print("\n" + "=" * 65)
    print("DONOR RESERVE SENSITIVITY ANALYSIS COMPLETE")
    print("=" * 65)
    print(results.to_string(index=False))
    print(f"\nSummary: {summary_path}")
    print(f"Report:  {report_path}")


if __name__ == "__main__":
    main()
