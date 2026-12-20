
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


PREDICTIONS_FILE = Path(
    "dashboard/rolling_monthly_validation/rolling_predictions.csv"
)
INVENTORY_FILE = Path(
    "data/processed/blood_bank_history_2025_processed.csv"
)
OUTPUT_DIR = Path("dashboard/day15_operational_risk")

KEYS = ["date", "hospital_id", "blood_group"]
ACTUAL = "units_requested"

MODELS = [
    "naive",
    "moving_average_7d",
    "exponential_smoothing",
    "random_forest",
    "xgboost",
]

INVENTORY_COLUMNS = [
    "unfulfilled_demand",
    "closing_stock",
    "units_expired",
    "emergency_requests",
    "units_transferred_in",
    "units_transferred_out",
]


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = predicted - actual
    underforecast_gap = np.maximum(actual - predicted, 0)

    return {
        "n": len(actual),
        "mae": mean_absolute_error(actual, predicted),
        "rmse": np.sqrt(mean_squared_error(actual, predicted)),
        "wape_pct": (
            np.abs(errors).sum() / np.abs(actual).sum() * 100
            if np.abs(actual).sum() > 0
            else np.nan
        ),
        "underforecast_rate_pct": (errors < 0).mean() * 100,
        "mean_underforecast_gap": underforecast_gap.mean(),
        "mean_signed_error": errors.mean(),
    }


def main():
    if not PREDICTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Predictions not found: {PREDICTIONS_FILE}"
        )

    if not INVENTORY_FILE.exists():
        raise FileNotFoundError(
            f"Inventory dataset not found: {INVENTORY_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    predictions = pd.read_csv(
        PREDICTIONS_FILE, parse_dates=["date"]
    )
    inventory = pd.read_csv(
        INVENTORY_FILE, parse_dates=["date"]
    )

    required_predictions = set(KEYS + [ACTUAL] + MODELS)
    required_inventory = set(KEYS + INVENTORY_COLUMNS)

    missing_predictions = sorted(
        required_predictions - set(predictions.columns)
    )
    missing_inventory = sorted(
        required_inventory - set(inventory.columns)
    )

    if missing_predictions:
        raise ValueError(
            f"Missing prediction columns: {missing_predictions}"
        )

    if missing_inventory:
        raise ValueError(
            f"Missing inventory columns: {missing_inventory}"
        )

    inventory_subset = inventory[KEYS + INVENTORY_COLUMNS].copy()

    merged = predictions.merge(
        inventory_subset,
        on=KEYS,
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    unmatched = int((merged["_merge"] != "both").sum())

    if unmatched:
        raise ValueError(
            f"{unmatched} prediction rows did not match inventory records."
        )

    merged = merged.drop(columns="_merge")

    # Confirm the target values agree across both files.
    source_actual = inventory[
        KEYS + [ACTUAL]
    ].rename(columns={ACTUAL: "source_actual"})

    merged = merged.merge(
        source_actual,
        on=KEYS,
        how="left",
        validate="one_to_one",
    )

    if not np.allclose(
        merged[ACTUAL].to_numpy(dtype=float),
        merged["source_actual"].to_numpy(dtype=float),
        equal_nan=True,
    ):
        raise ValueError(
            "Actual demand differs between prediction and inventory files."
        )

    merged = merged.drop(columns="source_actual")

    # Operational indicators describe existing outcomes.
    # Zero closing stock is a proxy, not proof of an intraday stockout.
    merged["unfulfilled_demand_day"] = (
        merged["unfulfilled_demand"].fillna(0) > 0
    )
    merged["zero_closing_stock_day"] = (
        merged["closing_stock"].fillna(0) <= 0
    )
    merged["expiry_day"] = merged["units_expired"].fillna(0) > 0

    merged["operational_risk_day"] = (
        merged["unfulfilled_demand_day"]
        | merged["zero_closing_stock_day"]
    )

    # Summarize overall forecast performance on matched records.
    overall_rows = []

    for model in MODELS:
        metrics = calculate_metrics(
            merged[ACTUAL], merged[model]
        )
        overall_rows.append({"model": model, **metrics})

    overall = pd.DataFrame(overall_rows).sort_values("mae")

    # Compare forecasting errors on days with and without each indicator.
    condition_columns = {
        "unfulfilled_demand": "unfulfilled_demand_day",
        "zero_closing_stock": "zero_closing_stock_day",
        "expiry": "expiry_day",
        "operational_risk": "operational_risk_day",
    }

    risk_rows = []

    for condition_name, condition_column in condition_columns.items():
        for condition_value, subset in merged.groupby(condition_column):
            label = "yes" if condition_value else "no"

            for model in MODELS:
                metrics = calculate_metrics(
                    subset[ACTUAL], subset[model]
                )

                risk_rows.append({
                    "condition": condition_name,
                    "condition_present": label,
                    "model": model,
                    **metrics,
                    "total_unfulfilled_units": subset[
                        "unfulfilled_demand"
                    ].fillna(0).sum(),
                    "total_expired_units": subset[
                        "units_expired"
                    ].fillna(0).sum(),
                })

    risk_comparison = pd.DataFrame(risk_rows)

    # Month-by-month performance on the matched prediction records.
    monthly_rows = []

    for month, subset in merged.groupby("validation_month"):
        for model in MODELS:
            monthly_rows.append({
                "validation_month": month,
                "model": model,
                **calculate_metrics(subset[ACTUAL], subset[model]),
            })

    monthly_comparison = pd.DataFrame(monthly_rows)

    # Inspect days when Random Forest underforecast and demand was
    # already unfulfilled. This identifies cases for further study.
    merged["rf_underforecast_gap"] = np.maximum(
        merged[ACTUAL] - merged["random_forest"], 0
    )

    high_risk = merged[
        merged["unfulfilled_demand_day"]
        & (merged["rf_underforecast_gap"] > 0)
    ].copy()

    high_risk = high_risk.sort_values(
        ["unfulfilled_demand", "rf_underforecast_gap"],
        ascending=False,
    )

    detail_columns = [
        "date",
        "hospital_id",
        "blood_group",
        ACTUAL,
        "random_forest",
        "rf_underforecast_gap",
        "unfulfilled_demand",
        "closing_stock",
        "units_expired",
        "emergency_requests",
    ]

    overall.to_csv(
        OUTPUT_DIR / "overall_forecast_performance.csv",
        index=False,
    )
    risk_comparison.to_csv(
        OUTPUT_DIR / "forecast_errors_by_operational_risk.csv",
        index=False,
    )
    monthly_comparison.to_csv(
        OUTPUT_DIR / "monthly_forecast_performance.csv",
        index=False,
    )
    high_risk[detail_columns].to_csv(
        OUTPUT_DIR / "rf_underforecast_unfulfilled_demand_cases.csv",
        index=False,
    )

    print("\nHERA Day 15 — Operational Risk Analysis")
    print("=" * 72)
    print(f"Matched prediction rows: {len(merged)}")
    print(f"Date range: {merged['date'].min().date()} to "
          f"{merged['date'].max().date()}")

    print("\nExisting operational indicators")
    print(f"Days with unfulfilled demand: "
          f"{merged['unfulfilled_demand_day'].sum()}")
    print(f"Days with zero closing stock: "
          f"{merged['zero_closing_stock_day'].sum()}")
    print(f"Days with recorded expiry: {merged['expiry_day'].sum()}")
    print(f"Days with unfulfilled demand or zero closing stock: "
          f"{merged['operational_risk_day'].sum()}")

    print("\nOverall forecast performance")
    print(overall.round(4).to_string(index=False))

    print("\nRandom Forest: operational-risk comparison")
    rf_risk = risk_comparison[
        (risk_comparison["model"] == "random_forest")
        & (
            risk_comparison["condition"].isin(
                ["unfulfilled_demand", "zero_closing_stock",
                 "operational_risk"]
            )
        )
    ]

    print(
        rf_risk[
            [
                "condition",
                "condition_present",
                "n",
                "mae",
                "underforecast_rate_pct",
                "mean_underforecast_gap",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nMonthly performance")
    print(monthly_comparison.round(4).to_string(index=False))

    print(f"\nRF underforecast cases with unfulfilled demand: "
          f"{len(high_risk)}")

    print(f"\nSaved outputs to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
