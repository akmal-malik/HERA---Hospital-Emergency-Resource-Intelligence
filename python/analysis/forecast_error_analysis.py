import pandas as pd
import numpy as np
from pathlib import Path

INPUT_FILE = Path(
    "dashboard/forecasting_comparison/test_predictions.csv"
)

OUTPUT_DIR = Path("dashboard/forecast_error_analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODELS = {
    "Naive baseline": "naive",
    "7-day moving average": "moving_average_7d",
    "Exponential smoothing": "exponential_smoothing",
    "Random Forest": "random_forest",
    "XGBoost": "xgboost",
}


def calculate_metrics(group, prediction_column):
    actual = group["units_requested"]
    predicted = group[prediction_column]
    errors = predicted - actual
    absolute_errors = errors.abs()

    total_actual = actual.sum()

    return pd.Series({
        "observations": len(group),
        "actual_demand": total_actual,
        "mae": absolute_errors.mean(),
        "rmse": np.sqrt((errors ** 2).mean()),
        "wape_pct": (
            absolute_errors.sum() / total_actual * 100
            if total_actual > 0 else np.nan
        ),
        "mean_error": errors.mean(),
    })


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Prediction file not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])

    required_columns = {
        "date",
        "hospital_id",
        "blood_group",
        "units_requested",
        *MODELS.values(),
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise ValueError("Prediction file contains no rows.")

    if df[list(MODELS.values())].isna().any().any():
        raise ValueError(
            "Missing model predictions detected. "
            "Resolve them before comparing errors."
        )

    # Error analysis by hospital and model
    hospital_results = []

    for model_name, column in MODELS.items():
        metrics = (
            df.groupby("hospital_id")
            .apply(
                lambda group: calculate_metrics(group, column),
                include_groups=False,
            )
            .reset_index()
        )
        metrics.insert(1, "model", model_name)
        hospital_results.append(metrics)

    hospital_results = pd.concat(
        hospital_results, ignore_index=True
    )
    hospital_results.to_csv(
        OUTPUT_DIR / "errors_by_hospital.csv", index=False
    )

    # Error analysis by blood group and model
    blood_group_results = []

    for model_name, column in MODELS.items():
        metrics = (
            df.groupby("blood_group")
            .apply(
                lambda group: calculate_metrics(group, column),
                include_groups=False,
            )
            .reset_index()
        )
        metrics.insert(1, "model", model_name)
        blood_group_results.append(metrics)

    blood_group_results = pd.concat(
        blood_group_results, ignore_index=True
    )
    blood_group_results.to_csv(
        OUTPUT_DIR / "errors_by_blood_group.csv", index=False
    )

    # Detailed errors for the best overall model
    best_model = "7-day moving average"
    best_column = MODELS[best_model]

    df["forecast_error"] = df[best_column] - df["units_requested"]
    df["absolute_error"] = df["forecast_error"].abs()

    df["error_direction"] = np.select(
        [
            df["forecast_error"] > 0,
            df["forecast_error"] < 0,
        ],
        [
            "Overforecast",
            "Underforecast",
        ],
        default="Exact forecast",
    )

    df.to_csv(
        OUTPUT_DIR / "moving_average_detailed_errors.csv",
        index=False,
    )

    # Aggregate by date to identify difficult forecasting days
    daily_results = (
        df.groupby("date")
        .apply(
            lambda group: calculate_metrics(group, best_column),
            include_groups=False,
        )
        .reset_index()
        .sort_values("mae", ascending=False)
    )

    daily_results.to_csv(
        OUTPUT_DIR / "errors_by_date.csv", index=False
    )

    # Summary of overforecasting and underforecasting
    error_summary = (
        df.groupby("error_direction")
        .agg(
            observations=("units_requested", "size"),
            actual_demand=("units_requested", "sum"),
            mean_absolute_error=("absolute_error", "mean"),
            mean_signed_error=("forecast_error", "mean"),
        )
        .reset_index()
    )

    error_summary.to_csv(
        OUTPUT_DIR / "forecast_bias_summary.csv", index=False
    )

    print("\nHERA Forecast Error Analysis")
    print("=" * 60)

    print("\nWorst hospitals for the 7-day moving average:")
    print(
        hospital_results[
            hospital_results["model"] == best_model
        ].sort_values("mae", ascending=False).to_string(index=False)
    )

    print("\nWorst blood groups for the 7-day moving average:")
    print(
        blood_group_results[
            blood_group_results["model"] == best_model
        ].sort_values("mae", ascending=False).to_string(index=False)
    )

    print("\nFive hardest dates to forecast:")
    print(daily_results.head(5).to_string(index=False))

    print("\nForecast bias summary:")
    print(error_summary.to_string(index=False))

    print(f"\nAnalysis files saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()