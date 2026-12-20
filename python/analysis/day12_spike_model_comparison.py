import pandas as pd
import numpy as np
from pathlib import Path

PREDICTIONS_FILE = Path(
    "dashboard/forecasting_comparison/test_predictions.csv"
)
HISTORY_FILE = Path(
    "data/processed/blood_bank_history_2025_processed.csv"
)
OUTPUT_DIR = Path("dashboard/day12_spike_model_comparison")

ACTUAL = "units_requested"
GROUP_COLS = ["hospital_id", "blood_group"]

MODELS = {
    "7-day moving average": "moving_average_7d",
    "Random Forest": "random_forest",
}


def calculate_metrics(frame, prediction_column):
    actual = frame[ACTUAL].astype(float)
    predicted = frame[prediction_column].astype(float)

    error = predicted - actual
    absolute_error = error.abs()
    total_actual = actual.sum()

    underforecast = predicted < actual
    overforecast = predicted > actual

    return {
        "observations": len(frame),
        "actual_demand": total_actual,
        "mae": absolute_error.mean(),
        "rmse": np.sqrt(np.mean(error ** 2)),
        "wape_pct": (
            absolute_error.sum() / total_actual * 100
            if total_actual > 0 else np.nan
        ),
        "mean_signed_error": error.mean(),
        "underforecast_count": int(underforecast.sum()),
        "underforecast_rate_pct": underforecast.mean() * 100,
        "overforecast_count": int(overforecast.sum()),
        "mean_underforecast_units": (
            (actual[underforecast] - predicted[underforecast]).mean()
            if underforecast.any() else 0.0
        ),
    }


def summarize_by_group(frame, group_columns):
    rows = []

    for group_key, group in frame.groupby(
        group_columns, sort=True, dropna=False
    ):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)

        row = dict(zip(group_columns, group_key))
        row["demand_condition"] = (
            "Spike" if bool(group["is_spike"].iloc[0])
            else "Non-spike"
        )

        for model_name, prediction_column in MODELS.items():
            metrics = calculate_metrics(group, prediction_column)

            for metric_name, value in metrics.items():
                row[f"{model_name}_{metric_name}"] = value

        rows.append(row)

    return pd.DataFrame(rows)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not PREDICTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Predictions not found: {PREDICTIONS_FILE}"
        )

    if not HISTORY_FILE.exists():
        raise FileNotFoundError(
            f"Processed history not found: {HISTORY_FILE}"
        )

    predictions = pd.read_csv(
        PREDICTIONS_FILE, parse_dates=["date"]
    )
    history = pd.read_csv(
        HISTORY_FILE, parse_dates=["date"]
    )

    prediction_columns = list(MODELS.values())

    required_predictions = {
        "date", *GROUP_COLS, ACTUAL, *prediction_columns
    }
    missing_predictions = (
        required_predictions - set(predictions.columns)
    )

    if missing_predictions:
        raise ValueError(
            "Missing prediction columns: "
            f"{sorted(missing_predictions)}"
        )

    required_history = {"date", *GROUP_COLS, ACTUAL}
    missing_history = required_history - set(history.columns)

    if missing_history:
        raise ValueError(
            "Missing history columns: "
            f"{sorted(missing_history)}"
        )

    if predictions.empty or history.empty:
        raise ValueError("Input data must not be empty.")

    if predictions.duplicated(
        ["date", *GROUP_COLS]
    ).any():
        raise ValueError(
            "Duplicate date/hospital/blood-group rows in predictions."
        )

    if history.duplicated(["date", *GROUP_COLS]).any():
        raise ValueError(
            "Duplicate date/hospital/blood-group rows in history."
        )

    if predictions[prediction_columns].isna().any().any():
        raise ValueError("Model predictions contain missing values.")

    # Build spike labels from full history, using past demand only.
    history = history.sort_values(
        GROUP_COLS + ["date"]
    ).copy()

    grouped = history.groupby(
        GROUP_COLS, sort=False
    )[ACTUAL]

    history["prior_7d_mean"] = grouped.transform(
        lambda s: s.shift(1).rolling(
            window=7, min_periods=3
        ).mean()
    )

    history["prior_7d_std"] = grouped.transform(
        lambda s: s.shift(1).rolling(
            window=7, min_periods=3
        ).std()
    )

    history["spike_threshold"] = (
        history["prior_7d_mean"]
        + 2 * history["prior_7d_std"]
    )

    history["is_spike"] = (
        history["prior_7d_std"].notna()
        & (history[ACTUAL] > history["spike_threshold"])
    )

    labels = history[
        [
            "date", *GROUP_COLS,
            "prior_7d_mean", "prior_7d_std",
            "spike_threshold", "is_spike",
        ]
    ]

    df = predictions.merge(
        labels,
        on=["date", *GROUP_COLS],
        how="left",
        validate="one_to_one",
    )

    if df["is_spike"].isna().any():
        raise ValueError(
            "Some predictions could not be matched to history."
        )

    df["is_spike"] = df["is_spike"].astype(bool)
    df["demand_condition"] = np.where(
        df["is_spike"], "Spike", "Non-spike"
    )

    # Overall comparison, evaluated on exactly the same rows.
    overall_rows = []

    for model_name, prediction_column in MODELS.items():
        row = {
            "model": model_name,
            "demand_condition": "All observations",
        }
        row.update(calculate_metrics(df, prediction_column))
        overall_rows.append(row)

    # Separate metrics for spike and non-spike observations.
    for condition in ["Spike", "Non-spike"]:
        subset = df[df["demand_condition"] == condition]

        for model_name, prediction_column in MODELS.items():
            row = {
                "model": model_name,
                "demand_condition": condition,
            }
            row.update(calculate_metrics(subset, prediction_column))
            overall_rows.append(row)

    comparison = pd.DataFrame(overall_rows)
    comparison.to_csv(
        OUTPUT_DIR / "model_comparison.csv", index=False
    )

    # Preserve row-level predictions and error information.
    for model_name, prediction_column in MODELS.items():
        df[f"{prediction_column}_error"] = (
            df[prediction_column] - df[ACTUAL]
        )
        df[f"{prediction_column}_absolute_error"] = (
            df[f"{prediction_column}_error"].abs()
        )

    df.to_csv(
        OUTPUT_DIR / "detailed_predictions.csv", index=False
    )

    # Check where spikes occur by hospital and blood group.
    spike_groups = summarize_by_group(
        df, ["hospital_id", "blood_group"]
    )
    spike_groups.to_csv(
        OUTPUT_DIR / "results_by_hospital_blood_group.csv",
        index=False,
    )

    print("\nHERA Day 12: Spike Forecast Comparison")
    print("=" * 72)
    print(f"Test observations: {len(df)}")
    print(
        f"Spike observations: {int(df['is_spike'].sum())}"
    )
    print(
        f"Non-spike observations: {int((~df['is_spike']).sum())}"
    )
    print("\nModel comparison:")
    print(
        comparison[
            [
                "model", "demand_condition", "observations",
                "mae", "rmse", "wape_pct",
                "mean_signed_error", "underforecast_rate_pct",
            ]
        ].round(4).to_string(index=False)
    )

    print(
        "\nDetailed results saved to:",
        OUTPUT_DIR.resolve(),
    )


if __name__ == "__main__":
    main()