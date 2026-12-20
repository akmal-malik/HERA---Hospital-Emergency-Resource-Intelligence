"""
HERA ◆ Blood Demand Forecasting — Baseline

Day 4, Step 1

Creates a naive time-series forecasting baseline:

    Tomorrow's demand = Today's demand

Forecasting is performed separately for each:
    Hospital × Blood Group

The purpose of this baseline is to establish a benchmark
before introducing more advanced forecasting models.
"""

import numpy as np
import pandas as pd

from python.utils.config import PROCESSED_OUTPUT_FILE


# ============================================================
# Configuration
# ============================================================

TEST_DAYS = 30


# ============================================================
# Load dataset
# ============================================================

def load_data():
    """Load and prepare the processed historical dataset."""

    df = pd.read_csv(
        PROCESSED_OUTPUT_FILE
    )

    df["date"] = pd.to_datetime(
        df["date"]
    )

    df = df.sort_values(
        [
            "hospital_id",
            "blood_group",
            "date"
        ]
    ).reset_index(drop=True)

    return df


# ============================================================
# Create naive forecast
# ============================================================

def create_naive_forecast(df):
    """
    Predict today's demand using the previous day's demand.

    For each hospital × blood group:

        forecast(t) = actual_demand(t-1)
    """

    df = df.copy()

    df["predicted_demand"] = (
        df.groupby(
            [
                "hospital_id",
                "blood_group"
            ]
        )["units_requested"]
        .shift(1)
    )

    return df


# ============================================================
# Time-aware train/test split
# ============================================================

def create_test_set(df):
    """
    Use the final TEST_DAYS of the dataset as the test period.

    No random splitting is used because this is time-series data.
    """

    max_date = df["date"].max()

    test_start = (
        max_date
        - pd.Timedelta(days=TEST_DAYS - 1)
    )

    test_df = df[
        df["date"] >= test_start
    ].copy()

    return test_df, test_start


# ============================================================
# Evaluation metrics
# ============================================================

def calculate_metrics(test_df):
    """Calculate MAE, RMSE and MAPE."""

    actual = test_df["units_requested"]
    predicted = test_df["predicted_demand"]

    valid = predicted.notna()

    actual = actual[valid]
    predicted = predicted[valid]

    # MAE
    mae = np.mean(
        np.abs(actual - predicted)
    )

    # RMSE
    rmse = np.sqrt(
        np.mean(
            (actual - predicted) ** 2
        )
    )

    # MAPE
    # Ignore zero-demand observations because
    # percentage error is undefined for zero.
    non_zero = actual != 0

    if non_zero.any():

        mape = np.mean(
            np.abs(
                (
                    actual[non_zero]
                    - predicted[non_zero]
                )
                / actual[non_zero]
            )
        ) * 100

    else:
        mape = np.nan

    return mae, rmse, mape


# ============================================================
# Per-group evaluation
# ============================================================

def calculate_group_metrics(test_df):
    """Calculate metrics for each hospital × blood group."""

    results = []

    for (hospital_id, blood_group), group in test_df.groupby(
        [
            "hospital_id",
            "blood_group"
        ]
    ):

        actual = group["units_requested"]
        predicted = group["predicted_demand"]

        valid = predicted.notna()

        actual = actual[valid]
        predicted = predicted[valid]

        if len(actual) == 0:
            continue

        mae = np.mean(
            np.abs(
                actual - predicted
            )
        )

        rmse = np.sqrt(
            np.mean(
                (actual - predicted) ** 2
            )
        )

        non_zero = actual != 0

        if non_zero.any():

            mape = np.mean(
                np.abs(
                    (
                        actual[non_zero]
                        - predicted[non_zero]
                    )
                    / actual[non_zero]
                )
            ) * 100

        else:
            mape = np.nan

        results.append(
            {
                "hospital_id": hospital_id,
                "blood_group": blood_group,
                "mae": mae,
                "rmse": rmse,
                "mape": mape,
            }
        )

    return pd.DataFrame(results)


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 70)
    print("HERA ◆ NAIVE DEMAND FORECASTING BASELINE")
    print("=" * 70)

    # --------------------------------------------------------
    # Load
    # --------------------------------------------------------

    df = load_data()

    print(
        f"\nDataset loaded: {len(df):,} records"
    )

    print(
        f"Date range: "
        f"{df['date'].min().date()} → "
        f"{df['date'].max().date()}"
    )

    # --------------------------------------------------------
    # Create forecast
    # --------------------------------------------------------

    df = create_naive_forecast(df)

    # --------------------------------------------------------
    # Create test set
    # --------------------------------------------------------

    test_df, test_start = create_test_set(
        df
    )

    print(
        f"\nTest period:"
        f" {test_start.date()} → "
        f"{df['date'].max().date()}"
    )

    print(
        f"Test records: "
        f"{len(test_df):,}"
    )

    # --------------------------------------------------------
    # Overall metrics
    # --------------------------------------------------------

    mae, rmse, mape = calculate_metrics(
        test_df
    )

    print("\n" + "=" * 70)
    print("OVERALL BASELINE PERFORMANCE")
    print("=" * 70)

    print(
        f"MAE  : {mae:.4f} units"
    )

    print(
        f"RMSE : {rmse:.4f} units"
    )

    if np.isnan(mape):

        print(
            "MAPE : N/A"
        )

    else:

        print(
            f"MAPE : {mape:.2f}%"
        )

    # --------------------------------------------------------
    # Group metrics
    # --------------------------------------------------------

    group_metrics = calculate_group_metrics(
        test_df
    )

    print("\n" + "=" * 70)
    print("HOSPITAL × BLOOD GROUP PERFORMANCE")
    print("=" * 70)

    print(
        group_metrics
        .sort_values("mae")
        .round(3)
        .to_string(index=False)
    )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("BASELINE COMPLETE")
    print("=" * 70)

    print(
        "\nThis naive forecast is now our benchmark."
    )

    print(
        "Future forecasting models must outperform "
        "this baseline to justify their additional complexity."
    )


if __name__ == "__main__":
    main()