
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
    {
        "seed": 49,
        "hospital_id": 1,
        "blood_group": "O-",
        "target_date": "2025-04-05",
    },
    {
        "seed": 44,
        "hospital_id": 3,
        "blood_group": "AB+",
        "target_date": "2025-06-30",
    },
]

THRESHOLDS = [20, 25, 30]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    original_seed = experiment.RANDOM_SEED
    original_threshold = generator.TRANSFER_SURPLUS_THRESHOLD

    try:
        for case in CASES:
            frames = []
            target = pd.Timestamp(case["target_date"])
            start = (target - pd.Timedelta(days=14)).strftime("%Y-%m-%d")
            end = target.strftime("%Y-%m-%d")

            for threshold in THRESHOLDS:
                experiment.RANDOM_SEED = case["seed"]
                generator.TRANSFER_SURPLUS_THRESHOLD = threshold

                df = experiment.simulate("shortage_prioritized")
                df = df[
                    (df["hospital_id"] == case["hospital_id"])
                    & (df["blood_group"] == case["blood_group"])
                    & (df["date"] >= start)
                    & (df["date"] <= end)
                ].copy()

                df["reserve_threshold"] = threshold
                frames.append(df)

            result = pd.concat(frames, ignore_index=True)

            columns = [
                "date",
                "reserve_threshold",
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

            label = (
                f"history_seed_{case['seed']}_"
                f"h{case['hospital_id']}_{case['blood_group']}"
            )

            path = OUTPUT_DIR / f"{label}.csv"
            result[columns].to_csv(path, index=False)

            print(f"\n--- {label} ---")
            print(result[columns].to_string(index=False))
            print(f"Saved: {path}")

    finally:
        experiment.RANDOM_SEED = original_seed
        generator.TRANSFER_SURPLUS_THRESHOLD = original_threshold


if __name__ == "__main__":
    main()
