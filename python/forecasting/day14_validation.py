import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

INPUT_FILE = Path(
    "data/processed/blood_bank_history_2025_processed.csv"
)
OUTPUT_DIR = Path("dashboard/day14_validation")

GROUP_COLS = ["hospital_id", "blood_group"]
TARGET = "units_requested"

VALIDATION_START = pd.Timestamp("2025-10-01")
VALIDATION_END = pd.Timestamp("2025-11-01")

ALPHA = 0.3


def metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    errors = predicted - actual

    total_actual = actual.sum()

    return {
        "n": len(actual),
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "wape_pct": (
            np.sum(np.abs(errors)) / total_actual * 100
            if total_actual > 0 else np.nan
        ),
        "mean_signed_error": np.mean(errors),
    }


def add_features(df):
    df = df.sort_values(GROUP_COLS + ["date"]).copy()
    grouped = df.groupby(GROUP_COLS, sort=False)

    for lag in [1, 7, 14, 30]:
        df[f"lag_{lag}_demand"] = grouped[TARGET].shift(lag)

    df["lag_1_emergency_ratio"] = (
        grouped["emergency_ratio"].shift(1)
    )
    df["lag_1_stock_coverage"] = (
        grouped["stock_coverage_days"].shift(1)
    )

    return df


def exponential_smoothing_predictions(group):
    values = group[TARGET].to_numpy(dtype=float)
    forecasts = np.full(len(values), np.nan)

    if len(values) == 0:
        return pd.Series(forecasts, index=group.index)

    smoothed = values[0]

    for i in range(1, len(values)):
        forecasts[i] = smoothed
        smoothed = ALPHA * values[i] + (1 - ALPHA) * smoothed

    return pd.Series(forecasts, index=group.index)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])
    df = df.sort_values(GROUP_COLS + ["date"]).reset_index(drop=True)

    required = {
        "date", *GROUP_COLS, TARGET,
        "emergency_ratio", "stock_coverage_days",
        "rolling_7_day_demand", "rolling_30_day_demand",
        "demand_growth", "day_of_week", "month", "week_of_year",
    }
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    df = add_features(df)

    # Construct comparable one-step-ahead baseline predictions.
    grouped = df.groupby(GROUP_COLS, sort=False)[TARGET]

    df["naive"] = grouped.shift(1)
    df["moving_average_7d"] = grouped.transform(
        lambda s: s.shift(1).rolling(7, min_periods=7).mean()
    )
    df["exponential_smoothing"] = (
        df.groupby(GROUP_COLS, sort=False, group_keys=False)
        .apply(exponential_smoothing_predictions)
        .sort_index()
    )

    # ML features: all demand/operational variables are lagged
    # or are precomputed calendar/history features.
    day_mapping = {
        "Monday": 0,
        "Tuesday": 1,
        "Wednesday": 2,
        "Thursday": 3,
        "Friday": 4,
        "Saturday": 5,
        "Sunday": 6,
    }

    df["day_of_week_encoded"] = df["day_of_week"].map(day_mapping)

    for col in ["hospital_id", "blood_group"]:
        df[col] = df[col].astype(str)

    categorical = pd.get_dummies(
        df[["hospital_id", "blood_group"]],
        columns=["hospital_id", "blood_group"],
        dtype=int,
    )

    feature_columns = [
        "lag_1_demand", "lag_7_demand",
        "lag_14_demand", "lag_30_demand",
        "lag_1_emergency_ratio", "lag_1_stock_coverage",
        "rolling_7_day_demand", "rolling_30_day_demand",
        "demand_growth", "day_of_week_encoded",
        "month", "week_of_year",
    ]

    X = pd.concat(
        [df[feature_columns].reset_index(drop=True),
         categorical.reset_index(drop=True)],
        axis=1,
    )

    # Drop rows missing required features. Do not use target values
    # as features for the same date.
    usable = (
        df[feature_columns].notna().all(axis=1)
        & df[TARGET].notna()
    )

    train_mask = usable & (df["date"] < VALIDATION_START)
    validation_mask = (
        usable
        & (df["date"] >= VALIDATION_START)
        & (df["date"] < VALIDATION_END)
    )

    train_indices = df.index[train_mask]
    validation_indices = df.index[validation_mask]

    if len(train_indices) == 0 or len(validation_indices) == 0:
        raise ValueError("Training or validation period is empty.")

    X_train = X.loc[train_indices]
    X_validation = X.loc[validation_indices]
    y_train = df.loc[train_indices, TARGET]
    y_validation = df.loc[validation_indices, TARGET]

    # Random Forest
    rf = RandomForestRegressor(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X_train, y_train)

    # XGBoost
    xgb = XGBRegressor(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=6,
        min_child_weight=3,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=42,
        n_jobs=-1,
    )
    xgb.fit(X_train, y_train)

    df.loc[validation_indices, "random_forest"] = rf.predict(
        X_validation
    )
    df.loc[validation_indices, "xgboost"] = xgb.predict(
        X_validation
    )

    # Restrict all comparisons to rows where every model has a forecast.
    model_columns = [
        "naive",
        "moving_average_7d",
        "exponential_smoothing",
        "random_forest",
        "xgboost",
    ]

    validation = df.loc[validation_indices].copy()
    validation = validation.dropna(subset=model_columns)

    if validation.empty:
        raise ValueError("No common rows available for comparison.")

    rows = []

    for column in model_columns:
        row = {"model": column}
        row.update(metrics(validation[TARGET], validation[column]))
        rows.append(row)

    comparison = pd.DataFrame(rows).sort_values("mae")

    validation.to_csv(
        OUTPUT_DIR / "october_predictions.csv", index=False
    )
    comparison.to_csv(
        OUTPUT_DIR / "october_model_comparison.csv", index=False
    )

    print("\nHERA Day 14 — October Validation")
    print("=" * 65)
    print(f"Training period: before {VALIDATION_START.date()}")
    print(
        f"Validation period: {VALIDATION_START.date()} to "
        f"{(VALIDATION_END - pd.Timedelta(days=1)).date()}"
    )
    print(f"Training rows: {len(train_indices)}")
    print(f"Common validation rows: {len(validation)}")
    print("\nModel comparison (sorted by MAE):")
    print(comparison.round(4).to_string(index=False))
    print(f"\nSaved outputs to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()