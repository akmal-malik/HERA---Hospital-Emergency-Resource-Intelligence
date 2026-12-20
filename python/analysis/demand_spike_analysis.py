import pandas as pd
import numpy as np
from pathlib import Path

INPUT_FILE = Path(
    "dashboard/forecasting_comparison/test_predictions.csv"
)

OUTPUT_DIR = Path("dashboard/demand_spike_analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ACTUAL = "units_requested"
FORECAST = "moving_average_7d"

GROUP_COLS = ["hospital_id", "blood_group"]


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Prediction file not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])
    df = df.sort_values(GROUP_COLS + ["date"]).copy()

    required = {
        "date", "hospital_id", "blood_group",
        ACTUAL, FORECAST
    }
    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise ValueError("Prediction file is empty.")

    # Compare demand with the previous seven-day history.
    # Shift first so today's actual demand is not part of its baseline.
    grouped = df.groupby(GROUP_COLS, sort=False)[ACTUAL]

    df["prior_7d_mean"] = grouped.transform(
        lambda s: s.shift(1).rolling(7, min_periods=3).mean()
    )

    df["prior_7d_std"] = grouped.transform(
        lambda s: s.shift(1).rolling(7, min_periods=3).std()
    )

    # Define a spike as demand above the prior mean by
    # at least 2 prior standard deviations.
    df["spike_threshold"] = (
        df["prior_7d_mean"] + 2 * df["prior_7d_std"]
    )

    df["is_spike"] = (
        df["prior_7d_std"].notna()
        & (df[ACTUAL] > df["spike_threshold"])
    )

    # Error convention: forecast minus actual.
    df["forecast_error"] = df[FORECAST] - df[ACTUAL]
    df["absolute_error"] = df["forecast_error"].abs()

    df["error_direction"] = np.select(
        [
            df["forecast_error"] > 0,
            df["forecast_error"] < 0,
        ],
        ["Overforecast", "Underforecast"],
        default="Exact forecast",
    )

    # Evaluate ordinary days versus spike days.
    df["demand_condition"] = np.where(
        df["is_spike"], "Spike", "Non-spike"
    )

    condition_summary = (
        df.groupby("demand_condition")
        .agg(
            observations=(ACTUAL, "size"),
            total_actual_demand=(ACTUAL, "sum"),
            mean_actual_demand=(ACTUAL, "mean"),
            mae=("absolute_error", "mean"),
            rmse=(
                "forecast_error",
                lambda x: np.sqrt(np.mean(x ** 2)),
            ),
            mean_signed_error=("forecast_error", "mean"),
        )
        .reset_index()
    )

    condition_summary.to_csv(
        OUTPUT_DIR / "spike_vs_non_spike.csv", index=False
    )

    # Summarize spikes by hospital and blood group.
    spike_rows = df[df["is_spike"]].copy()

    if not spike_rows.empty:
        spike_groups = (
            spike_rows.groupby(GROUP_COLS)
            .agg(
                spike_count=(ACTUAL, "size"),
                total_spike_demand=(ACTUAL, "sum"),
                mean_spike_demand=(ACTUAL, "mean"),
                mean_absolute_error=("absolute_error", "mean"),
                mean_signed_error=("forecast_error", "mean"),
            )
            .reset_index()
            .sort_values(
                ["spike_count", "mean_absolute_error"],
                ascending=False,
            )
        )
    else:
        spike_groups = pd.DataFrame(
            columns=[
                *GROUP_COLS, "spike_count",
                "total_spike_demand", "mean_spike_demand",
                "mean_absolute_error", "mean_signed_error",
            ]
        )

    spike_groups.to_csv(
        OUTPUT_DIR / "spikes_by_hospital_blood_group.csv",
        index=False,
    )

    # List the largest observed demand spikes.
    largest_spikes = spike_rows.sort_values(
        ACTUAL, ascending=False
    ).copy()

    largest_spikes.to_csv(
        OUTPUT_DIR / "largest_demand_spikes.csv", index=False
    )

    # Test a simple diagnostic adjustment:
    # use the larger of the moving average and prior 7-day mean
    # plus one standard deviation.
    # This is an experimental rule, not a validated recommendation.
    df["spike_adjusted_forecast"] = np.maximum(
        df[FORECAST],
        df["prior_7d_mean"] + df["prior_7d_std"],
    )

    valid = df["spike_adjusted_forecast"].notna()
    adjusted = df.loc[valid]
    actual = adjusted[ACTUAL]

    comparison = pd.DataFrame([
        {
            "model": "7-day moving average",
            "n": len(adjusted),
            "mae": (
                adjusted[ACTUAL] - adjusted[FORECAST]
            ).abs().mean(),
            "rmse": np.sqrt(
                (
                    adjusted[ACTUAL] - adjusted[FORECAST]
                ).pow(2).mean()
            ),
        },
        {
            "model": "Experimental spike-adjusted rule",
            "n": len(adjusted),
            "mae": (actual - adjusted["spike_adjusted_forecast"])
                .abs().mean(),
            "rmse": np.sqrt(
                (
                    actual - adjusted["spike_adjusted_forecast"]
                ).pow(2).mean()
            ),
        },
    ])

    comparison.to_csv(
        OUTPUT_DIR / "spike_adjustment_comparison.csv",
        index=False,
    )

    print("\nHERA Demand Spike Analysis")
    print("=" * 60)

    print("\nSpike definition:")
    print("Actual demand > prior 7-day mean + 2 standard deviations")

    print("\nSpike vs non-spike forecast errors:")
    print(condition_summary.to_string(index=False))

    print("\nHospital/blood-group combinations with the most spikes:")
    print(spike_groups.head(10).to_string(index=False))

    print("\nLargest observed demand spikes:")
    print(
        largest_spikes[
            [
                "date", "hospital_id", "blood_group",
                ACTUAL, FORECAST, "prior_7d_mean",
                "prior_7d_std", "forecast_error",
            ]
        ].head(10).to_string(index=False)
        if not largest_spikes.empty
        else "No spikes identified under the selected definition."
    )

    print("\nForecast comparison on the same valid rows:")
    print(comparison.to_string(index=False))

    print(f"\nResults saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()