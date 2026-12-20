
"""
HERA ◆ — Hospital and Blood-Group Transfer Impact Analysis

Compares donor reserve thresholds 20, 25, and 30 across 10 paired
random seeds. Generates breakdowns by hospital and blood group.

All operational data is synthetic. This is not clinical validation.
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
    PROJECT_ROOT / "dashboard" / "transfer_impact_breakdown"
)
DOCS_DIR = PROJECT_ROOT / "docs"

GROUP_METRICS = [
    "units_requested",
    "units_transfused",
    "unfulfilled_demand",
    "units_expired",
    "units_transferred_in",
    "units_transferred_out",
    "stockout_records",
]


def summarize_groups(df, dimensions):
    """Aggregate outcomes and calculate correctly weighted fulfillment."""
    result = (
        df.groupby(dimensions, as_index=False)
        .agg(
            units_requested=("units_requested", "sum"),
            units_transfused=("units_transfused", "sum"),
            unfulfilled_demand=("unfulfilled_demand", "sum"),
            units_expired=("units_expired", "sum"),
            units_transferred_in=("units_transferred_in", "sum"),
            units_transferred_out=("units_transferred_out", "sum"),
            stockout_records=(
                "unfulfilled_demand",
                lambda values: int((values > 0).sum()),
            ),
            inventory_days=("closing_stock", "sum"),
        )
    )

    result["fulfillment_rate_pct"] = (
        100 * result["units_transfused"]
        / result["units_requested"].where(
            result["units_requested"] != 0
        )
    ).fillna(0)

    result["unfulfilled_rate_pct"] = (
        100 * result["unfulfilled_demand"]
        / result["units_requested"].where(
            result["units_requested"] != 0
        )
    ).fillna(0)

    return result


def run_experiments():
    """Run every threshold against the same seed-specific event streams."""
    original_seed = experiment.RANDOM_SEED
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD

    hospital_results = []
    group_results = []
    combined_results = []

    try:
        for seed in SEEDS:
            experiment.RANDOM_SEED = seed

            for threshold in THRESHOLDS:
                generator.TRANSFER_SURPLUS_THRESHOLD = threshold

                run_name = f"seed_{seed}_reserve_{threshold}"
                print(f"Running {run_name}...")

                df = experiment.simulate("shortage_prioritized")
                experiment.validate_results(df, run_name)

                hospital = summarize_groups(df, ["hospital_id"])
                hospital["seed"] = seed
                hospital["donor_reserve_threshold"] = threshold
                hospital_results.append(hospital)

                blood_group = summarize_groups(df, ["blood_group"])
                blood_group["seed"] = seed
                blood_group["donor_reserve_threshold"] = threshold
                group_results.append(blood_group)

                overall = experiment.summarize(df, run_name)
                overall["seed"] = seed
                overall["donor_reserve_threshold"] = threshold
                combined_results.append(overall)

    finally:
        experiment.RANDOM_SEED = original_seed
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold

    return (
        pd.concat(hospital_results, ignore_index=True),
        pd.concat(group_results, ignore_index=True),
        pd.DataFrame(combined_results),
    )


def create_paired_differences(results, dimension):
    """Compare each group against reserve 20 within each seed."""
    metrics = [
        "units_requested",
        "units_transfused",
        "unfulfilled_demand",
        "units_expired",
        "units_transferred_in",
        "stockout_records",
        "fulfillment_rate_pct",
        "unfulfilled_rate_pct",
    ]

    output = []

    for metric in metrics:
        pivot = results.pivot(
            index=["seed", dimension],
            columns="donor_reserve_threshold",
            values=metric,
        )

        for threshold in [25, 30]:
            delta = pivot[threshold] - pivot[20]

            for (seed, category), difference in delta.items():
                output.append({
                    "dimension": dimension,
                    "category": category,
                    "seed": seed,
                    "comparison": f"{threshold} vs 20",
                    "metric": metric,
                    "difference": difference,
                })

    return pd.DataFrame(output)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    hospitals, groups, overall = run_experiments()

    hospitals.to_csv(
        OUTPUT_DIR / "hospital_seed_results.csv", index=False
    )
    groups.to_csv(
        OUTPUT_DIR / "blood_group_seed_results.csv", index=False
    )
    overall.to_csv(
        OUTPUT_DIR / "overall_seed_results.csv", index=False
    )

    hospital_diffs = create_paired_differences(
        hospitals, "hospital_id"
    )
    group_diffs = create_paired_differences(
        groups, "blood_group"
    )

    hospital_diffs.to_csv(
        OUTPUT_DIR / "hospital_paired_differences.csv", index=False
    )
    group_diffs.to_csv(
        OUTPUT_DIR / "blood_group_paired_differences.csv", index=False
    )

    # Summarize paired unfulfilled-demand differences for each category.
    focus = pd.concat(
        [hospital_diffs, group_diffs],
        ignore_index=True,
    )
    focus = focus[focus["metric"] == "unfulfilled_demand"]

    summary = (
        focus.groupby(
            ["dimension", "category", "comparison"],
            as_index=False,
        )
        .agg(
            mean_change=("difference", "mean"),
            std_change=("difference", "std"),
            seeds_improved=("difference", lambda s: int((s < 0).sum())),
            seeds_unchanged=("difference", lambda s: int((s == 0).sum())),
            seeds_worsened=("difference", lambda s: int((s > 0).sum())),
        )
    )

    summary.to_csv(
        OUTPUT_DIR / "unfulfilled_demand_impact_summary.csv",
        index=False,
    )

    report = [
        "# HERA — Redistribution Impact by Hospital and Blood Group",
        "",
        "## Design",
        "",
        f"- Seeds: {SEEDS[0]}–{SEEDS[-1]} ({len(SEEDS)} seeds).",
        f"- Donor reserves: {THRESHOLDS}.",
        f"- Total simulations: {len(SEEDS) * len(THRESHOLDS)}.",
        "- Comparisons are paired within each seed.",
        "- Negative unmet-demand differences mean fewer unfulfilled units "
        "than reserve 20; positive differences mean more.",
        "- Data are synthetic and do not establish clinical effectiveness.",
        "",
        "## Overall mean outcomes",
        "",
        "| Reserve | Requested | Unfulfilled | Fulfillment (%) | "
        "Expired | Transfers | Stockout records |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for threshold in THRESHOLDS:
        part = overall[
            overall["donor_reserve_threshold"] == threshold
        ]
        report.append(
            f"| {threshold} "
            f"| {part['requested'].mean():.1f} "
            f"| {part['unfulfilled_demand'].mean():.1f} "
            f"| {part['fulfillment_rate_pct'].mean():.4f} "
            f"| {part['expired_units'].mean():.1f} "
            f"| {part['transfer_in'].mean():.1f} "
            f"| {part['stockout_records'].mean():.1f} |"
        )

    report.extend([
        "",
        "## Hospital and blood-group unmet-demand impact",
        "",
        "Changes are compared with reserve 20. A category's mean change is "
        "averaged over the 10 paired seeds.",
        "",
        "| Level | Category | Comparison | Mean change | "
        "Improved seeds | Unchanged | Worsened seeds |",
        "|---|---|---|---:|---:|---:|---:|",
    ])

    for _, row in summary.iterrows():
        report.append(
            f"| {row['dimension']} | {row['category']} "
            f"| {row['comparison']} "
            f"| {row['mean_change']:.2f} "
            f"| {row['seeds_improved']} "
            f"| {row['seeds_unchanged']} "
            f"| {row['seeds_worsened']} |"
        )

    report.extend([
        "",
        "## Interpretation",
        "",
        "- These results describe the configured simulation, not real hospitals.",
        "- A group-level increase in unmet demand is a signal to investigate, "
        "not proof that the threshold caused a clinical risk.",
        "- Check both the mean paired change and how consistently it appears "
        "across seeds.",
        "- Do not select a threshold using unmet demand alone; review expiry, "
        "stockout records, inventory, and transfer volume together.",
        "",
        "## Output files",
        "",
        "- `hospital_seed_results.csv`",
        "- `blood_group_seed_results.csv`",
        "- `overall_seed_results.csv`",
        "- `hospital_paired_differences.csv`",
        "- `blood_group_paired_differences.csv`",
        "- `unfulfilled_demand_impact_summary.csv`",
        "",
    ])

    report_path = DOCS_DIR / "transfer_impact_breakdown.md"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print("\nAnalysis complete.")
    print(f"Results: {OUTPUT_DIR}")
    print(f"Report: {report_path}")
    print("\nUnfulfilled-demand impact:")
    print(summary.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
