"""
HERA ◆ Blood Demand Forecasting — 7-Day Moving Average

Day 4, Step 2

Forecast:
    predicted demand = average demand from previous 7 days

Forecasting is performed separately for:
    Hospital × Blood Group

This model is compared against the naive baseline.
"""

import numpy as np
import pandas as pd

from python.utils.config import PROCESSED_OUTPUT_FILE


# ============================================================
# Configuration
# ============================================================

WINDOW_SIZE = 7
TEST_DAYS = 30


# ============================================================
# Load dataset
# ============================================================

def load_data():
    """Load and prepare the processed dataset."""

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
# Create moving-average forecast
# ============================================================

def create_forecast(df):
    """
    Calculate a 7-day historical moving average.

    shift(1) ensures today's demand is excluded.

    Therefore:

        forecast(t)
        =
        mean(demand(t-1) ... demand(t-7))
    """

    df = df.copy()

    grouped = df.groupby(
        [
            "hospital_id",
            "blood_group"
        ]
    )["units_requested"]

    df["predicted_demand"] = (
        grouped
        .transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=WINDOW_SIZE,
                    min_periods=WINDOW_SIZE
                )
                .mean()
        )
    )

    return df


# ============================================================
# Create test set
# ============================================================

def create_test_set(df):

    max_date = df["date"].max()

    test_start = (
        max_date
        - pd.Timedelta(
            days=TEST_DAYS - 1
        )
    )

    test_df = df[
        df["date"] >= test_start
    ].copy()

    return test_df, test_start


# ============================================================
# Calculate metrics
# ============================================================

def calculate_metrics(test_df):

    actual = test_df["units_requested"]
    predicted = test_df["predicted_demand"]

    valid = predicted.notna()

    actual = actual[valid]
    predicted = predicted[valid]

    # MAE
    mae = np.mean(
        np.abs(
            actual - predicted
        )
    )

    # RMSE
    rmse = np.sqrt(
        np.mean(
            (actual - predicted) ** 2
        )
    )

    # MAPE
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
# Per hospital × blood group metrics
# ============================================================

def calculate_group_metrics(test_df):

    results = []

    for (
        hospital_id,
        blood_group
    ), group in test_df.groupby(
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
    print("HERA ◆ 7-DAY MOVING AVERAGE FORECAST")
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

    df = create_forecast(df)

    # --------------------------------------------------------
    # Test period
    # --------------------------------------------------------

    test_df, test_start = create_test_set(
        df
    )

    print(
        f"\nForecast method:"
        f" {WINDOW_SIZE}-day moving average"
    )

    print(
        f"Test period:"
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
    print("MOVING AVERAGE PERFORMANCE")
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
    # Comparison with naive baseline
    # --------------------------------------------------------

    naive_mae = 2.4825
    naive_rmse = 3.4913
    naive_mape = 78.97

    print("\n" + "=" * 70)
    print("BASELINE COMPARISON")
    print("=" * 70)

    print(
        f"{'Metric':<10}"
        f"{'Naive':>15}"
        f"{'Moving Avg':>18}"
    )

    print("-" * 45)

    print(
        f"{'MAE':<10}"
        f"{naive_mae:>15.4f}"
        f"{mae:>18.4f}"
    )

    print(
        f"{'RMSE':<10}"
        f"{naive_rmse:>15.4f}"
        f"{rmse:>18.4f}"
    )

    print(
        f"{'MAPE':<10}"
        f"{naive_mape:>14.2f}%"
        f"{mape:>17.2f}%"
    )

    # --------------------------------------------------------
    # Improvement
    # --------------------------------------------------------

    mae_improvement = (
        (naive_mae - mae)
        / naive_mae
    ) * 100

    rmse_improvement = (
        (naive_rmse - rmse)
        / naive_rmse
    ) * 100

    print("\n" + "=" * 70)
    print("IMPROVEMENT OVER NAIVE BASELINE")
    print("=" * 70)

    print(
        f"MAE improvement : "
        f"{mae_improvement:.2f}%"
    )

    print(
        f"RMSE improvement: "
        f"{rmse_improvement:.2f}%"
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
    # Final
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("7-DAY MOVING AVERAGE COMPLETE")
    print("=" * 70)

    if mae < naive_mae:

        print(
            "\n✓ Moving average outperformed "
            "the naive baseline."
        )

    else:

        print(
            "\n✗ Moving average did not outperform "
            "the naive baseline."
        )

    print(
        "\nNext step: evaluate whether a more "
        "adaptive forecasting method improves performance."
    )


if __name__ == "__main__":
    main()