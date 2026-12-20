"""
HERA ◆ Blood Bank Historical Dataset Preprocessing

Reads the validated synthetic historical dataset, creates
time-series and inventory intelligence features, and saves
the processed dataset.

All features are derived from the synthetic dataset.
"""

import pandas as pd

from python.utils.config import (
    SYNTHETIC_OUTPUT_FILE,
    PROCESSED_OUTPUT_FILE,
)


def safe_divide(numerator, denominator):
    """
    Safely divide two pandas Series.

    Returns 0 when the denominator is zero.
    """
    return numerator.div(denominator.replace(0, pd.NA)).fillna(0)


def preprocess_dataset():
    print("=" * 60)
    print("HERA DATA PREPROCESSING")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Load dataset
    # ---------------------------------------------------------

    print("\nLoading synthetic dataset...")

    df = pd.read_csv(SYNTHETIC_OUTPUT_FILE)

    print(f"Rows loaded    : {len(df):,}")
    print(f"Columns loaded : {len(df.columns)}")

    # ---------------------------------------------------------
    # 2. Convert date and sort
    # ---------------------------------------------------------

    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values(
        by=["hospital_id", "blood_group", "date"]
    ).reset_index(drop=True)

    # ---------------------------------------------------------
    # 3. Calendar features
    # ---------------------------------------------------------

    df["day_of_week"] = df["date"].dt.day_name()

    df["month"] = df["date"].dt.month

    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)

    # ---------------------------------------------------------
    # 4. Historical demand features
    #
    # Shift by one day so today's demand is NOT included
    # when calculating historical demand features.
    # ---------------------------------------------------------

    grouped_demand = df.groupby(
        ["hospital_id", "blood_group"]
    )["units_requested"]

    df["rolling_7_day_demand"] = (
        grouped_demand
        .transform(
            lambda x: x.shift(1).rolling(
                window=7,
                min_periods=1
            ).mean()
        )
        .fillna(0)
    )

    df["rolling_30_day_demand"] = (
        grouped_demand
        .transform(
            lambda x: x.shift(1).rolling(
                window=30,
                min_periods=1
            ).mean()
        )
        .fillna(0)
    )

    # ---------------------------------------------------------
    # 5. Demand growth
    #
    # Positive value = recent demand is higher
    # Negative value = recent demand is lower
    # ---------------------------------------------------------

    df["demand_growth"] = safe_divide(
        df["rolling_7_day_demand"],
        df["rolling_30_day_demand"]
    ) - 1

    df["demand_growth"] = df["demand_growth"].replace(
        [float("inf"), float("-inf")],
        0
    )

    # ---------------------------------------------------------
    # 6. Stock coverage
    #
    # Approximate number of days current closing stock can
    # cover based on historical 7-day average demand.
    # ---------------------------------------------------------

    df["stock_coverage_days"] = safe_divide(
        df["closing_stock"],
        df["rolling_7_day_demand"]
    )

    # ---------------------------------------------------------
    # 7. Expiry rate
    #
    # Units expired relative to available inventory entering
    # the day's expiry calculation.
    # ---------------------------------------------------------

    available_inventory = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
    )

    df["expiry_rate"] = safe_divide(
        df["units_expired"],
        available_inventory
    )

    # ---------------------------------------------------------
    # 8. Emergency demand ratio
    #
    # Percentage of requested demand associated with
    # emergency requests.
    # ---------------------------------------------------------

    df["emergency_ratio"] = safe_divide(
        df["emergency_requests"],
        df["units_requested"]
    )

    # ---------------------------------------------------------
    # 9. Round continuous features
    # ---------------------------------------------------------

    numeric_features = [
        "rolling_7_day_demand",
        "rolling_30_day_demand",
        "demand_growth",
        "stock_coverage_days",
        "expiry_rate",
        "emergency_ratio",
    ]

    df[numeric_features] = df[numeric_features].round(4)

    # ---------------------------------------------------------
    # 10. Convert date back to YYYY-MM-DD for CSV
    # ---------------------------------------------------------

    df["date"] = df["date"].dt.strftime("%Y-%m-%d")

    # ---------------------------------------------------------
    # 11. Save processed dataset
    # ---------------------------------------------------------

    df.to_csv(
        PROCESSED_OUTPUT_FILE,
        index=False
    )

    # ---------------------------------------------------------
    # 12. Summary
    # ---------------------------------------------------------

    print("\n" + "=" * 60)
    print("PREPROCESSING COMPLETE")
    print("=" * 60)

    print(f"Rows generated     : {len(df):,}")
    print(f"Columns generated  : {len(df.columns)}")
    print(f"Output             : {PROCESSED_OUTPUT_FILE}")

    print("\nNew features:")

    new_features = [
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

    for feature in new_features:
        print(f"  ✓ {feature}")

    print("\nProcessed dataset ready for EDA and visualization.")


if __name__ == "__main__":
    preprocess_dataset()