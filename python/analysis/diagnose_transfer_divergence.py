
"""Diagnose reserve-threshold effects without changing existing scripts."""

from pathlib import Path

import pandas as pd

import python.data.generate_dataset as generator
import python.analysis.compare_transfer_policies as experiment

OUTPUT_DIR = (
    Path(__file__).resolve().parents[2]
    / "dashboard"
    / "transfer_divergence_diagnostic"
)

CASES = [
    {"seed": 49, "blood_group": "O-", "hospital_id": None},
    {"seed": 44, "blood_group": None, "hospital_id": 3},
]

THRESHOLDS = [20, 25, 30]


def run_case(seed, threshold):
    experiment.RANDOM_SEED = seed
    generator.TRANSFER_SURPLUS_THRESHOLD = threshold

    df = experiment.simulate("shortage_prioritized")
    experiment.validate_results(df, f"diagnostic_seed_{seed}_reserve_{threshold}")

    return df


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    original_seed = experiment.RANDOM_SEED
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD

    try:
        for case in CASES:
            frames = []

            for threshold in THRESHOLDS:
                df = run_case(case["seed"], threshold)

                if case["blood_group"] is not None:
                    subset = df[
                        df["blood_group"] == case["blood_group"]
                    ].copy()
                    label = f"seed_{case['seed']}_{case['blood_group']}"
                else:
                    subset = df[
                        df["hospital_id"].astype(str)
                        == str(case["hospital_id"])
                    ].copy()
                    label = (
                        f"seed_{case['seed']}_hospital_"
                        f"{case['hospital_id']}"
                    )

                subset["reserve_threshold"] = threshold
                frames.append(subset)

            combined = pd.concat(frames, ignore_index=True)

            # Keep only dates where at least one threshold differs
            # in unfulfilled demand for the selected case.
            pivot = combined.pivot_table(
                index="date",
                columns="reserve_threshold",
                values="unfulfilled_demand",
                aggfunc="sum",
                fill_value=0,
            )

            varying_dates = pivot.index[
                pivot.nunique(axis=1) > 1
            ]

            details = combined[
                combined["date"].isin(varying_dates)
            ].sort_values(["date", "reserve_threshold"])

            output_path = OUTPUT_DIR / f"{label}.csv"
            details.to_csv(output_path, index=False)

            print(f"\n{'=' * 75}")
            print(f"{label}")
            print(f"Dates with different unfulfilled demand: {len(varying_dates)}")
            print(f"Saved: {output_path}")

            columns = [
                "date",
                "reserve_threshold",
                "hospital_id",
                "blood_group",
                "opening_stock",
                "units_received",
                "units_transferred_in",
                "units_transferred_out",
                "units_requested",
                "units_transfused",
                "unfulfilled_demand",
                "units_expired",
                "closing_stock",
            ]

            if details.empty:
                print("No differing dates found in this case.")
            else:
                print(details[columns].to_string(index=False))

    finally:
        experiment.RANDOM_SEED = original_seed
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold


if __name__ == "__main__":
    main()
