"""
HERA ◆ Multi-Seed Donor Reserve Sensitivity Analysis

Tests reserve thresholds 20, 25, and 30 across 10 seeds.
Each seed is paired across all thresholds.

This is synthetic experimentation, not clinical validation.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

import python.data.generate_dataset as generator
import python.analysis.compare_transfer_policies as experiment


SEEDS = list(range(42, 52))
THRESHOLDS = [20, 25, 30]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "dashboard"
    / "transfer_threshold_multiseed"
)
DOCS_DIR = PROJECT_ROOT / "docs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    original_seed = experiment.RANDOM_SEED
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD

    runs = []

    try:
        for seed in SEEDS:
            experiment.RANDOM_SEED = seed

            for threshold in THRESHOLDS:
                generator.TRANSFER_SURPLUS_THRESHOLD = threshold

                policy_name = f"seed_{seed}_reserve_{threshold}"
                print(
                    f"Running seed {seed}, "
                    f"donor reserve {threshold}..."
                )

                df = experiment.simulate("shortage_prioritized")
                experiment.validate_results(df, policy_name)

                result = experiment.summarize(df, policy_name)
                result["seed"] = seed
                result["donor_reserve_threshold"] = threshold
                runs.append(result)

                print(
                    f"  Unfulfilled: "
                    f"{result['unfulfilled_demand']:,} | "
                    f"Fulfillment: "
                    f"{result['fulfillment_rate_pct']:.4f}% | "
                    f"Expired: {result['expired_units']:,} | "
                    f"Transfers: {result['transfer_in']:,}"
                )

    finally:
        # Restore imported module settings even if a run fails.
        experiment.RANDOM_SEED = original_seed
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold

    per_seed = pd.DataFrame(runs).sort_values(
        ["seed", "donor_reserve_threshold"]
    )

    per_seed_path = OUTPUT_DIR / "per_seed_results.csv"
    per_seed.to_csv(per_seed_path, index=False)

    metrics = [
        "unfulfilled_demand",
        "fulfillment_rate_pct",
        "expired_units",
        "transfer_in",
        "stockout_records",
        "ending_inventory",
        "transfused",
    ]

    summary = (
        per_seed.groupby("donor_reserve_threshold")[metrics]
        .agg(["mean", "std", "min", "max"])
        .round(4)
    )

    summary_path = OUTPUT_DIR / "aggregate_summary.csv"
    summary.to_csv(summary_path)

    # Paired comparisons: within each seed, compare 25 and 30
    # against reserve 20 using identical random event streams.
    paired = per_seed.pivot(
        index="seed",
        columns="donor_reserve_threshold",
        values=metrics,
    )

    differences = []

    for threshold in [25, 30]:
        for metric in metrics:
            delta = (
                paired[(metric, threshold)]
                - paired[(metric, 20)]
            )

            differences.append({
                "comparison": f"{threshold} vs 20",
                "metric": metric,
                "mean_paired_difference": delta.mean(),
                "std_paired_difference": delta.std(ddof=1),
                "seeds_improved": int(
                    (delta > 0).sum()
                    if metric == "fulfillment_rate_pct"
                    else (delta < 0).sum()
                ),
                "seeds_unchanged": int((delta == 0).sum()),
                "seeds_worsened": int(
                    (delta < 0).sum()
                    if metric == "fulfillment_rate_pct"
                    else (delta > 0).sum()
                ),
            })

    difference_df = pd.DataFrame(differences)
    difference_path = OUTPUT_DIR / "paired_differences.csv"
    difference_df.to_csv(difference_path, index=False)

    report_lines = [
        "# HERA Multi-Seed Donor Reserve Sensitivity Analysis",
        "",
        "## Experiment design",
        "",
        f"- Random seeds: {SEEDS[0]} through {SEEDS[-1]} "
        f"({len(SEEDS)} seeds).",
        f"- Donor reserve thresholds: {THRESHOLDS}.",
        f"- Total simulations: {len(SEEDS) * len(THRESHOLDS)}.",
        "- Within each seed, all thresholds share the same "
        "event-specific random streams.",
        "- Inventory, replenishment, and expiry evolve under each "
        "threshold's own inventory trajectory.",
        "- All simulations passed the configured inventory, demand, "
        "record uniqueness, and transfer-conservation checks.",
        "",
        "## Aggregate results",
        "",
        "Values below are means across seeds; variation is available "
        "in `aggregate_summary.csv`.",
        "",
        "| Reserve | Mean unfulfilled | Mean fulfillment rate | "
        "Mean expired | Mean transfers | Mean stockout records |",
        "|---:|---:|---:|---:|---:|---:|",
    ]

    for threshold in THRESHOLDS:
        subset = per_seed[
            per_seed["donor_reserve_threshold"] == threshold
        ]

        report_lines.append(
            f"| {threshold} | "
            f"{subset['unfulfilled_demand'].mean():.2f} | "
            f"{subset['fulfillment_rate_pct'].mean():.4f}% | "
            f"{subset['expired_units'].mean():.2f} | "
            f"{subset['transfer_in'].mean():.2f} | "
            f"{subset['stockout_records'].mean():.2f} |"
        )

    report_lines.extend([
        "",
        "## Paired differences",
        "",
        "A negative difference means the higher-reserve setting "
        "produced a lower value for that metric than reserve 20. "
        "For fulfillment rate, negative means worse.",
        "",
        "| Comparison | Metric | Mean difference | "
        "Seeds improved | Unchanged | Worsened |",
        "|---|---|---:|---:|---:|---:|",
    ])

    for _, row in difference_df.iterrows():
        report_lines.append(
            f"| {row['comparison']} | {row['metric']} | "
            f"{row['mean_paired_difference']:.4f} | "
            f"{row['seeds_improved']} | "
            f"{row['seeds_unchanged']} | "
            f"{row['seeds_worsened']} |"
        )

    report_lines.extend([
        "",
        "## Interpretation cautions",
        "",
        "Ten seeds provide a useful initial robustness check, not "
        "proof of universal performance. The results depend on the "
        "synthetic demand, replenishment, transfer, and expiry rules.",
        "The reserve values are simulation parameters, not clinical "
        "recommendations. The expiry model is aggregate and does not "
        "track individual units or actual shelf lives.",
        "",
        "The preferred threshold should be assessed using unmet demand, "
        "fulfillment, expiry, stockouts, and transfer volume together.",
        "",
        "## Output files",
        "",
        "- `per_seed_results.csv`",
        "- `aggregate_summary.csv`",
        "- `paired_differences.csv`",
        "",
    ])

    report_path = DOCS_DIR / "transfer_threshold_multiseed.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    print("\n" + "=" * 72)
    print("MULTI-SEED EXPERIMENT COMPLETE")
    print("=" * 72)
    print("\nMean outcomes by donor reserve:")
    print(
        per_seed.groupby("donor_reserve_threshold")[
            [
                "unfulfilled_demand",
                "fulfillment_rate_pct",
                "expired_units",
                "transfer_in",
                "stockout_records",
            ]
        ].mean().round(4).to_string()
    )

    print("\nPaired differences against reserve 20:")
    print(
        difference_df[
            difference_df["metric"].isin([
                "unfulfilled_demand",
                "fulfillment_rate_pct",
                "expired_units",
                "transfer_in",
                "stockout_records",
            ])
        ].round(4).to_string(index=False)
    )

    print(f"\nPer-seed results: {per_seed_path}")
    print(f"Aggregate summary: {summary_path}")
    print(f"Paired differences: {difference_path}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
