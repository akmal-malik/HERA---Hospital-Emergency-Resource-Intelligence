
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor


INPUT_FILE = Path("data/processed/blood_bank_history_2025_processed.csv")
OUTPUT_DIR = Path("dashboard/rolling_monthly_validation")

GROUP_COLS = ["hospital_id", "blood_group"]
TARGET = "units_requested"
ALPHA = 0.3

VALIDATION_MONTHS = range(7, 13)

LAG_FEATURES = [
    "lag_1_demand",
    "lag_7_demand",
    "lag_14_demand",
    "lag_30_demand",
    "lag_1_emergency_ratio",
    "lag_1_stock_coverage",
]

OTHER_FEATURES = [
    "rolling_7_day_demand",
    "rolling_30_day_demand",
    "demand_growth",
    "day_of_week_encoded",
    "month",
    "week_of_year",
]


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = predicted - actual
    total_actual = np.abs(actual).sum()

    return {
        "n": len(actual),
        "mae": mean_absolute_error(actual, predicted),
        "rmse": np.sqrt(mean_squared_error(actual, predicted)),
        "wape_pct": (
            np.abs(errors).sum() / total_actual * 100
            if total_actual > 0
            else np.nan
        ),
        "mean_signed_error": errors.mean(),
        "underforecast_rate_pct": (predicted < actual).mean() * 100,
    }


def prepare_data():
    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])
    df = df.sort_values(GROUP_COLS + ["date"]).reset_index(drop=True)

    required = [
        "date",
        "hospital_id",
        "blood_group",
        TARGET,
        "emergency_ratio",
        "stock_coverage_days",
        "rolling_7_day_demand",
        "rolling_30_day_demand",
        "demand_growth",
        "month",
        "week_of_year",
        "day_of_week",
    ]

    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    grouped = df.groupby(GROUP_COLS, sort=False)[TARGET]

    df["lag_1_demand"] = grouped.shift(1)
    df["lag_7_demand"] = grouped.shift(7)
    df["lag_14_demand"] = grouped.shift(14)
    df["lag_30_demand"] = grouped.shift(30)

    df["lag_1_emergency_ratio"] = (
        df.groupby(GROUP_COLS, sort=False)["emergency_ratio"].shift(1)
    )
    df["lag_1_stock_coverage"] = (
        df.groupby(GROUP_COLS, sort=False)["stock_coverage_days"].shift(1)
    )

    weekday_map = {
        "Monday": 0,
        "Tuesday": 1,
        "Wednesday": 2,
        "Thursday": 3,
        "Friday": 4,
        "Saturday": 5,
        "Sunday": 6,
    }

    if pd.api.types.is_numeric_dtype(df["day_of_week"]):
        df["day_of_week_encoded"] = pd.to_numeric(
            df["day_of_week"], errors="coerce"
        )
    else:
        df["day_of_week_encoded"] = (
            df["day_of_week"].astype(str).map(weekday_map)
        )

    # Create a consistent set of hospital and blood-group columns.
    categorical = pd.get_dummies(
        df[["hospital_id", "blood_group"]].astype(str),
        columns=["hospital_id", "blood_group"],
        dtype=int,
    )

    feature_columns = LAG_FEATURES + OTHER_FEATURES

    numeric_features = df[feature_columns].replace(
        [np.inf, -np.inf], np.nan
    )

    # Keep a stable row index for joining features and predictions.
    X = pd.concat(
        [
            numeric_features.reset_index(drop=True),
            categorical.reset_index(drop=True),
        ],
        axis=1,
    )

    usable = (
        X.notna().all(axis=1)
        & df[TARGET].notna()
        & df["date"].notna()
    )

    return df, X, usable


def add_baseline_predictions(df):
    df = df.copy()

    grouped = df.groupby(GROUP_COLS, sort=False)[TARGET]

    df["naive"] = grouped.shift(1)

    df["moving_average_7d"] = grouped.transform(
        lambda series: series.shift(1).rolling(
            window=7, min_periods=7
        ).mean()
    )

    # One-step-ahead exponential smoothing.
    # Each forecast uses only observations available before that date.
    df["exponential_smoothing"] = np.nan

    for _, group in df.groupby(GROUP_COLS, sort=False):
        actual = group[TARGET].to_numpy(dtype=float)
        forecasts = np.full(len(group), np.nan)
        smoothed = actual[0]

        for i in range(1, len(group)):
            forecasts[i] = smoothed
            smoothed = ALPHA * actual[i] + (1 - ALPHA) * smoothed

        df.loc[group.index, "exponential_smoothing"] = forecasts

    return df


def make_models():
    return {
        "random_forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
        "xgboost": XGBRegressor(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=6,
            min_child_weight=3,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
        ),
    }


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df, X, usable = prepare_data()
    df = add_baseline_predictions(df)

    baseline_models = [
        "naive",
        "moving_average_7d",
        "exponential_smoothing",
    ]

    all_predictions = []
    monthly_metrics = []

    for month in VALIDATION_MONTHS:
        validation_start = pd.Timestamp(year=2025, month=month, day=1)
        validation_end = validation_start + pd.offsets.MonthBegin(1)

        train_mask = usable & (df["date"] < validation_start)
        validation_mask = (
            usable
            & (df["date"] >= validation_start)
            & (df["date"] < validation_end)
        )

        train_idx = df.index[train_mask]
        validation_idx = df.index[validation_mask]

        if len(train_idx) == 0 or len(validation_idx) == 0:
            raise ValueError(
                f"No training or validation rows for month {month}"
            )

        X_train = X.loc[train_idx]
        y_train = df.loc[train_idx, TARGET]

        X_validation = X.loc[validation_idx]
        validation = df.loc[validation_idx].copy()

        print(f"\n{'=' * 65}")
        print(f"Validation month: {validation_start:%B %Y}")
        print(f"Training through: {(validation_start - pd.Timedelta(days=1)):%Y-%m-%d}")
        print(f"Training rows: {len(train_idx)}")
        print(f"Validation rows: {len(validation_idx)}")

        predictions = validation[
            ["date", "hospital_id", "blood_group", TARGET]
        ].copy()

        for model_name in baseline_models:
            predictions[model_name] = df.loc[
                validation_idx, model_name
            ].to_numpy()

        for model_name, model in make_models().items():
            model.fit(X_train, y_train)
            predictions[model_name] = model.predict(X_validation)

        prediction_columns = baseline_models + [
            "random_forest",
            "xgboost",
        ]

        # Use the same observations for every model in this month's
        # comparison to ensure a fair comparison.
        predictions = predictions.dropna(
            subset=prediction_columns + [TARGET]
        )

        predictions["validation_month"] = validation_start.strftime("%Y-%m")

        all_predictions.append(predictions)

        for model_name in prediction_columns:
            metrics = calculate_metrics(
                predictions[TARGET],
                predictions[model_name],
            )

            monthly_metrics.append({
                "validation_month": validation_start.strftime("%Y-%m"),
                "model": model_name,
                **metrics,
            })

        print(f"Common comparison rows: {len(predictions)}")

    predictions_df = pd.concat(all_predictions, ignore_index=True)
    monthly_df = pd.DataFrame(monthly_metrics)

    # Pooled out-of-month predictions, not an average of monthly metrics.
    overall_rows = []

    for model_name in [
        "naive",
        "moving_average_7d",
        "exponential_smoothing",
        "random_forest",
        "xgboost",
    ]:
        overall_rows.append({
            "model": model_name,
            **calculate_metrics(
                predictions_df[TARGET],
                predictions_df[model_name],
            ),
        })

    overall_df = pd.DataFrame(overall_rows).sort_values("mae")

    predictions_df.to_csv(
        OUTPUT_DIR / "rolling_predictions.csv", index=False
    )
    monthly_df.to_csv(
        OUTPUT_DIR / "monthly_model_comparison.csv", index=False
    )
    overall_df.to_csv(
        OUTPUT_DIR / "overall_model_comparison.csv", index=False
    )

    print(f"\n{'=' * 65}")
    print("MONTH-BY-MONTH MODEL COMPARISON")
    print(monthly_df.round(4).to_string(index=False))

    print(f"\n{'=' * 65}")
    print("OVERALL POOLED RESULTS — JULY TO DECEMBER")
    print(overall_df.round(4).to_string(index=False))

    print(f"\nSaved results to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
