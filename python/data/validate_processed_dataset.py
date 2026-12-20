"""
HERA ◆ Processed Blood Bank Dataset Validation

Validates the feature-engineered dataset before EDA,
visualization, and forecasting.
"""

import numpy as np
import pandas as pd

from python.utils.config import (
    PROCESSED_OUTPUT_FILE,
    EXPECTED_RECORDS,
)


REQUIRED_COLUMNS = [
    "date",
    "hospital_id",
    "hospital_type",
    "blood_group",
    "opening_stock",
    "units_received",
    "units_requested",
    "units_transfused",
    "unfulfilled_demand",
    "emergency_requests",
    "units_expired",
    "units_transferred_in",
    "units_transferred_out",
    "closing_stock",
    "day_of_week",
    "month",
    "week_of_year",
    "rolling_7_day_demand",
    "rolling_30_day_demand",
    "demand_growth",
    "stock_coverage_days",
    "expiry_rate",
    "emergency_ratio",
]


def check(condition, success_message, failure_message):
    """Print validation result and return condition."""
    if condition:
        print(f"[PASS] {success_message}")
        return True

    print(f"[FAIL] {failure_message}")
    return False


def validate_processed_dataset():
    print("=" * 60)
    print("HERA PROCESSED DATASET VALIDATION")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Load dataset
    # ---------------------------------------------------------

    df = pd.read_csv(PROCESSED_OUTPUT_FILE)

    print(f"\nDataset loaded: {len(df):,} rows")

    all_passed = True

    # ---------------------------------------------------------
    # 2. Required columns
    # ---------------------------------------------------------

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    all_passed &= check(
        len(missing_columns) == 0,
        "All required columns exist.",
        f"Missing columns: {missing_columns}"
    )

    # ---------------------------------------------------------
    # 3. Row count
    # ---------------------------------------------------------

    all_passed &= check(
        len(df) == EXPECTED_RECORDS,
        f"Row count is correct: {EXPECTED_RECORDS:,}.",
        f"Expected {EXPECTED_RECORDS:,} rows but found {len(df):,}."
    )

    # ---------------------------------------------------------
    # 4. Date validation
    # ---------------------------------------------------------

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    invalid_dates = df["date"].isna().sum()

    all_passed &= check(
        invalid_dates == 0,
        "All dates are valid.",
        f"Found {invalid_dates} invalid dates."
    )

    # ---------------------------------------------------------
    # 5. Duplicate records
    # ---------------------------------------------------------

    duplicates = df.duplicated(
        subset=[
            "hospital_id",
            "date",
            "blood_group"
        ]
    ).sum()

    all_passed &= check(
        duplicates == 0,
        "No duplicate hospital/date/blood-group records.",
        f"Found {duplicates} duplicate records."
    )

    # ---------------------------------------------------------
    # 6. Missing values
    # ---------------------------------------------------------

    missing_values = df[REQUIRED_COLUMNS].isna().sum().sum()

    all_passed &= check(
        missing_values == 0,
        "No missing values in required columns.",
        f"Found {missing_values} missing values."
    )

    # ---------------------------------------------------------
    # 7. Infinite values
    # ---------------------------------------------------------

    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns

    infinite_values = np.isinf(
        df[numeric_columns].to_numpy()
    ).sum()

    all_passed &= check(
        infinite_values == 0,
        "No infinite numeric values.",
        f"Found {infinite_values} infinite numeric values."
    )

    # ---------------------------------------------------------
    # 8. Calendar feature validation
    # ---------------------------------------------------------

    valid_months = df["month"].between(1, 12).all()

    valid_weeks = df["week_of_year"].between(1, 53).all()

    valid_days = df["day_of_week"].isin([
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]).all()

    all_passed &= check(
        valid_months,
        "Month values are valid.",
        "Invalid month values detected."
    )

    all_passed &= check(
        valid_weeks,
        "Week-of-year values are valid.",
        "Invalid week-of-year values detected."
    )

    all_passed &= check(
        valid_days,
        "Day-of-week values are valid.",
        "Invalid day-of-week values detected."
    )

    # ---------------------------------------------------------
    # 9. Rolling demand validation
    # ---------------------------------------------------------

    non_negative_rolling = (
        (df["rolling_7_day_demand"] >= 0).all()
        and
        (df["rolling_30_day_demand"] >= 0).all()
    )

    all_passed &= check(
        non_negative_rolling,
        "Rolling demand features are non-negative.",
        "Negative rolling demand values detected."
    )

    # ---------------------------------------------------------
    # 10. Stock coverage validation
    # ---------------------------------------------------------

    valid_stock_coverage = (
        df["stock_coverage_days"] >= 0
    ).all()

    all_passed &= check(
        valid_stock_coverage,
        "Stock coverage values are valid.",
        "Negative stock coverage values detected."
    )

    # ---------------------------------------------------------
    # 11. Rate feature validation
    # ---------------------------------------------------------

    valid_expiry_rate = (
        df["expiry_rate"].between(0, 1).all()
    )

    valid_emergency_ratio = (
        df["emergency_ratio"].between(0, 1).all()
    )

    all_passed &= check(
        valid_expiry_rate,
        "Expiry rates are between 0 and 1.",
        "Invalid expiry rate values detected."
    )

    all_passed &= check(
        valid_emergency_ratio,
        "Emergency ratios are between 0 and 1.",
        "Invalid emergency ratio values detected."
    )

    # ---------------------------------------------------------
    # 12. Demand growth validation
    # ---------------------------------------------------------

    valid_growth = (
        df["demand_growth"]
        .replace([np.inf, -np.inf], np.nan)
        .notna()
        .all()
    )

    all_passed &= check(
        valid_growth,
        "Demand growth contains no invalid infinite/NaN values.",
        "Invalid demand growth values detected."
    )

    # ---------------------------------------------------------
    # 13. Inventory values
    # ---------------------------------------------------------

    inventory_columns = [
        "opening_stock",
        "units_received",
        "units_requested",
        "units_transfused",
        "unfulfilled_demand",
        "emergency_requests",
        "units_expired",
        "units_transferred_in",
        "units_transferred_out",
        "closing_stock",
    ]

    negative_inventory_values = (
        df[inventory_columns] < 0
    ).sum().sum()

    all_passed &= check(
        negative_inventory_values == 0,
        "All inventory and demand values are non-negative.",
        f"Found {negative_inventory_values} negative values."
    )

    # ---------------------------------------------------------
    # 14. Feature relationship checks
    # ---------------------------------------------------------

    demand_relationship = (
        df["units_transfused"]
        + df["unfulfilled_demand"]
        == df["units_requested"]
    ).all()

    all_passed &= check(
        demand_relationship,
        "Fulfilled + unfulfilled demand equals requested demand.",
        "Demand relationship is inconsistent."
    )

    # ---------------------------------------------------------
    # 15. Print feature summary
    # ---------------------------------------------------------

    print("\nFeature summary:")

    feature_columns = [
        "rolling_7_day_demand",
        "rolling_30_day_demand",
        "demand_growth",
        "stock_coverage_days",
        "expiry_rate",
        "emergency_ratio",
    ]

    print(
        df[feature_columns]
        .describe()
        .round(3)
        .to_string()
    )

    # ---------------------------------------------------------
    # Final result
    # ---------------------------------------------------------

    print("\n" + "=" * 60)

    if all_passed:
        print("ALL PROCESSED DATASET VALIDATION CHECKS PASSED")
    else:
        print("PROCESSED DATASET VALIDATION FAILED")

    print("=" * 60)

    return all_passed


if __name__ == "__main__":
    success = validate_processed_dataset()

    if not success:
        raise SystemExit(1)