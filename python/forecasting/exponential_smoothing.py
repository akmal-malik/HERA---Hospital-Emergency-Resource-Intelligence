"""
HERA ◆ Blood Demand Forecasting — Exponential Smoothing

Day 4, Step 3

Uses simple exponential smoothing independently for each:

    Hospital × Blood Group

Recent observations receive more weight than older observations.

The model is evaluated on the same final 30-day test period
used by the previous forecasting baselines.
"""

import numpy as np
import pandas as pd

from python.utils.config import PROCESSED_OUTPUT_FILE


# ============================================================
# Configuration
# ============================================================

TEST_DAYS = 30

# Smoothing factor.
#
# Higher alpha:
#   More responsive to recent demand.
#
# Lower alpha:
#   Smoother and less reactive.
#
# 0.3 is our initial baseline value.
ALPHA = 0.3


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
# Simple exponential smoothing
# ============================================================

def exponential_smoothing(values, alpha):
    """
    Calculate one-step-ahead simple exponential smoothing.

    For each time t:

        S(t) = alpha * X(t)
             + (1 - alpha) * S(t-1)

    The forecast for t is the smoothed value from t-1.
    """

    values = np.asarray(
        values,
        dtype=float
    )

    smoothed = np.zeros(
        len(values)
    )

    if len(values) == 0:
        return smoothed

    smoothed[0] = values[0]

    for i in range(1, len(values)):

        smoothed[i] = (
            alpha * values[i]
            + (1 - alpha) * smoothed[i - 1]
        )

    forecasts = np.empty(
        len(values)
    )

    forecasts[0] = np.nan

    forecasts[1:] = smoothed[:-1]

    return forecasts


# ============================================================
# Create forecasts
# ============================================================

def create_forecast(df):
    """
    Generate exponential-smoothing forecasts independently
    for every hospital × blood group.
    """

    df = df.copy()

    df["predicted_demand"] = np.nan

    for (
        hospital_id,
        blood_group
    ), group in df.groupby(
        [
            "hospital_id",
            "blood_group"
        ]
    ):

        indices = group.index

        values = group[
            "units_requested"
        ].values

        forecasts = exponential_smoothing(
            values,
            ALPHA
        )

        df.loc[
            indices,
            "predicted_demand"
        ] = forecasts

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

    return pd.DataFrame(
        results
    )


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 70)
    print("HERA ◆ EXPONENTIAL SMOOTHING FORECAST")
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
    # Forecast
    # --------------------------------------------------------

    df = create_forecast(
        df
    )

    # --------------------------------------------------------
    # Test period
    # --------------------------------------------------------

    test_df, test_start = create_test_set(
        df
    )

    print(
        f"\nSmoothing factor (alpha): "
        f"{ALPHA}"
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
    # Overall performance
    # --------------------------------------------------------

    mae, rmse, mape = calculate_metrics(
        test_df
    )

    print("\n" + "=" * 70)
    print("EXPONENTIAL SMOOTHING PERFORMANCE")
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
    # Compare all models
    # --------------------------------------------------------

    naive_mae = 2.4825
    naive_rmse = 3.4913
    naive_mape = 78.97

    moving_mae = 1.8770
    moving_rmse = 2.5881
    moving_mape = 56.62

    print("\n" + "=" * 70)
    print("FORECASTING MODEL COMPARISON")
    print("=" * 70)

    print(
        f"{'Model':<25}"
        f"{'MAE':>12}"
        f"{'RMSE':>12}"
        f"{'MAPE':>12}"
    )

    print("-" * 61)

    print(
        f"{'Naive':<25}"
        f"{naive_mae:>12.4f}"
        f"{naive_rmse:>12.4f}"
        f"{naive_mape:>11.2f}%"
    )

    print(
        f"{'7-Day Moving Average':<25}"
        f"{moving_mae:>12.4f}"
        f"{moving_rmse:>12.4f}"
        f"{moving_mape:>11.2f}%"
    )

    print(
        f"{'Exponential Smoothing':<25}"
        f"{mae:>12.4f}"
        f"{rmse:>12.4f}"
        f"{mape:>11.2f}%"
    )

    # --------------------------------------------------------
    # Improvement over moving average
    # --------------------------------------------------------

    improvement = (
        (moving_mae - mae)
        / moving_mae
    ) * 100

    print("\n" + "=" * 70)
    print("IMPROVEMENT OVER 7-DAY MOVING AVERAGE")
    print("=" * 70)

    print(
        f"MAE improvement: "
        f"{improvement:.2f}%"
    )

    # --------------------------------------------------------
    # Group performance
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
    print("EXPONENTIAL SMOOTHING COMPLETE")
    print("=" * 70)

    if mae < moving_mae:

        print(
            "\n✓ Exponential smoothing "
            "outperformed the 7-day moving average."
        )

    else:

        print(
            "\n✗ Exponential smoothing did not "
            "outperform the 7-day moving average."
        )


if __name__ == "__main__":
    main()