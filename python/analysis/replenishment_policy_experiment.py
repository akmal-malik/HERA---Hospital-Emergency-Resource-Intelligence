
"""HERA Day 6: Controlled replenishment policy experiment.

Strategies:
A. Current replenishment baseline.
B. Deterministic replenishment toward target at the reorder point.
C. Deterministic replenishment with a three-day reorder point.

This is synthetic experimentation, not clinical validation.
"""

import math
from pathlib import Path

import pandas as pd

import python.data.generate_dataset as generator
import python.analysis.compare_transfer_policies as experiment


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "replenishment_policy_experiment"
DOCS_DIR = PROJECT_ROOT / "docs"

SEEDS = list(range(42, 52))
STRATEGIES = ["A_current", "B_deterministic", "C_three_day_reorder"]


def replenishment_for_strategy(opening_stock, expected_demand, strategy):
    """Calculate replenishment without changing the original generator."""

    lead_time = generator.LEAD_TIME_DAYS
    coverage_days = generator.INITIAL_COVERAGE_DAYS

    if strategy == "A_current":
        # Reproduce the current experiment baseline.
        return experiment.replenishment(
            opening_stock,
            expected_demand,
            experiment.cell_rng(
                CURRENT_DATE[0],
                CURRENT_DATE[1],
                CURRENT_DATE[2],
                "replenishment",
            ),
        )

    if strategy == "B_deterministic":
        reorder_point = math.ceil(expected_demand * lead_time)
    elif strategy == "C_three_day_reorder":
        reorder_point = math.ceil(expected_demand * 3)
    else:
        raise ValueError(f"Unknown strategy: {strategy}")

    target_stock = math.ceil(expected_demand * coverage_days)

    if opening_stock <= reorder_point:
        return max(target_stock - opening_stock, 0)

    return 0


# Context used only to reproduce the baseline's existing random stream.
CURRENT_DATE = (None, None, None)


def simulate_strategy(seed, strategy):
    """Run the simulator while substituting only replenishment behavior."""

    import random

    original_seed = experiment.RANDOM_SEED
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD
    original_replenishment = experiment.replenishment

    experiment.RANDOM_SEED = seed

    # Each strategy is evaluated with the same transfer policy and seed.
    def strategy_replenishment(opening_stock, expected_demand, rng):
        if strategy == "A_current":
            return original_replenishment(
                opening_stock, expected_demand, rng
            )

        lead_time = (
            generator.LEAD_TIME_DAYS
            if strategy == "B_deterministic"
            else 3
        )

        reorder_point = math.ceil(expected_demand * lead_time)
        target_stock = math.ceil(
            expected_demand * generator.INITIAL_COVERAGE_DAYS
        )

        if opening_stock <= reorder_point:
            return max(target_stock - opening_stock, 0)

        return 0

    try:
        experiment.replenishment = strategy_replenishment

        df = experiment.simulate("shortage_prioritized")
        experiment.validate_results(df, f"{strategy}_seed_{seed}")
        result = experiment.summarize(df, f"{strategy}_seed_{seed}")

        result["seed"] = seed
        result["strategy"] = strategy
        return result

    finally:
        experiment.RANDOM_SEED = original_seed
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold
        experiment.replenishment = original_replenishment


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    for seed in SEEDS:
        for strategy in STRATEGIES:
            print(f"Running seed {seed}, strategy {strategy}...")
            results.append(simulate_strategy(seed, strategy))

    per_seed = pd.DataFrame(results)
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
        per_seed.groupby("strategy")[metrics]
        .agg(["mean", "std", "min", "max"])
        .round(4)
    )

    summary_path = OUTPUT_DIR / "aggregate_summary.csv"
    summary.to_csv(summary_path)

    print("\n=== Mean results across 10 seeds ===")
    print(
        per_seed.groupby("strategy")[metrics]
        .mean()
        .round(4)
        .to_string()
    )

    print(f"\nSaved per-seed results: {per_seed_path}")
    print(f"Saved aggregate summary: {summary_path}")


if __name__ == "__main__":
    main()
