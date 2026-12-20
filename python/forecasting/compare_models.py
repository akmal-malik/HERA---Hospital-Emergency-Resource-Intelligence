
"""HERA Day 9: Unified, time-aware demand forecast comparison."""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data/processed/blood_bank_history_2025_processed.csv"
OUTPUT = ROOT / "dashboard/forecasting_comparison"

TEST_START = pd.Timestamp("2025-12-02")
ALPHA = 0.3
WINDOW = 7
TARGET = "units_requested"
GROUPS = ["hospital_id", "blood_group"]


def load_data():
    df = pd.read_csv(INPUT, parse_dates=["date"])
    df = df.sort_values(GROUPS + ["date"]).reset_index(drop=True)

    required = GROUPS + ["date", TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df.duplicated(GROUPS + ["date"]).any():
        raise ValueError("Duplicate hospital/group/date records found.")

    return df


def add_lag_features(df):
    df = df.copy()
    grouped = df.groupby(GROUPS, sort=False)[TARGET]

    for lag in (1, 7, 14, 30):
        df[f"lag_{lag}_demand"] = grouped.shift(lag)

    df["lag_1_emergency_ratio"] = (
        df.groupby(GROUPS, sort=False)["emergency_ratio"].shift(1)
    )
    df["lag_1_stock_coverage"] = (
        df.groupby(GROUPS, sort=False)["stock_coverage_days"].shift(1)
    )

    return df


def exponential_smoothing_forecast(values, alpha=ALPHA):
    """One-step-ahead forecasts; today's actual is never its own forecast."""
    values = np.asarray(values, dtype=float)
    forecasts = np.full(len(values), np.nan)

    if len(values) < 2:
        return forecasts

    smoothed = values[0]
    forecasts[1] = smoothed

    for i in range(1, len(values)):
        smoothed = alpha * values[i] + (1 - alpha) * smoothed
        if i + 1 < len(values):
            forecasts[i + 1] = smoothed

    return forecasts


def add_predictions(df):
    df = add_lag_features(df)

    grouped = df.groupby(GROUPS, sort=False)[TARGET]
    df["naive"] = grouped.shift(1)
    df["moving_average_7d"] = (
        grouped.transform(
            lambda s: s.shift(1).rolling(WINDOW, min_periods=WINDOW).mean()
        )
    )

    df["exponential_smoothing"] = np.nan
    for _, group in df.groupby(GROUPS, sort=False):
        df.loc[group.index, "exponential_smoothing"] = (
            exponential_smoothing_forecast(group[TARGET].to_numpy())
        )

    return df


def prepare_ml_features(df):
    """Build ML features using only prior demand/ratio/coverage values."""
    df = df.copy()

    # Calendar features are known in advance.
    df["day_of_week_num"] = df["date"].dt.dayofweek
    df["month_num"] = df["date"].dt.month
    df["week_num"] = df["date"].dt.isocalendar().week.astype(int)

    # Historical rolling demand: explicitly exclude the current target.
    group = df.groupby(GROUPS, sort=False)[TARGET]
    df["rolling_7_prior"] = group.transform(
        lambda s: s.shift(1).rolling(7, min_periods=7).mean()
    )
    df["rolling_30_prior"] = group.transform(
        lambda s: s.shift(1).rolling(30, min_periods=30).mean()
    )
    df["demand_growth_prior"] = (
        df["rolling_7_prior"] / df["rolling_30_prior"].replace(0, np.nan) - 1
    )

    df["lag_1_emergency_ratio"] = (
        df.groupby(GROUPS, sort=False)["emergency_ratio"].shift(1)
    )
    df["lag_1_stock_coverage"] = (
        df.groupby(GROUPS, sort=False)["stock_coverage_days"].shift(1)
    )

    return df


def metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    valid = np.isfinite(actual) & np.isfinite(predicted)
    actual, predicted = actual[valid], predicted[valid]

    if len(actual) == 0:
        return {"n": 0, "mae": np.nan, "rmse": np.nan, "wape_pct": np.nan}

    total_actual = np.abs(actual).sum()
    wape = (
        np.abs(actual - predicted).sum() / total_actual * 100
        if total_actual > 0 else np.nan
    )
    return {
        "n": len(actual),
        "mae": mean_absolute_error(actual, predicted),
        "rmse": np.sqrt(mean_squared_error(actual, predicted)),
        "wape_pct": wape,
    }


def main():
    warnings.filterwarnings("default")
    OUTPUT.mkdir(parents=True, exist_ok=True)

    df = load_data()
    if df["date"].max() < TEST_START:
        raise ValueError("Dataset does not reach the configured test period.")

    df = add_predictions(df)
    df = prepare_ml_features(df)

    # Same calendar test period for all models.
    test_mask = df["date"] >= TEST_START
    train_mask = df["date"] < TEST_START

    # Drop rows without historical values needed by ML.
    feature_cols = [
        "lag_1_demand", "lag_7_demand", "lag_14_demand", "lag_30_demand",
        "lag_1_emergency_ratio", "lag_1_stock_coverage",
        "rolling_7_prior", "rolling_30_prior", "demand_growth_prior",
        "day_of_week_num", "month_num", "week_num",
    ]

    ml_df = df.dropna(subset=feature_cols).copy()
    train = ml_df[ml_df["date"] < TEST_START].copy()
    test = ml_df[ml_df["date"] >= TEST_START].copy()

    # Fit categorical encoding on training data, then align test columns.
    train_x = pd.get_dummies(
        train[feature_cols + GROUPS],
        columns=GROUPS,
        dtype=int,
    )
    test_x = pd.get_dummies(
        test[feature_cols + GROUPS],
        columns=GROUPS,
        dtype=int,
    )
    test_x = test_x.reindex(columns=train_x.columns, fill_value=0)

    rf = RandomForestRegressor(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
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

    rf.fit(train_x, train[TARGET])
    xgb.fit(train_x, train[TARGET])

    # Keep prediction records for all baseline models.
    prediction_columns = [
        "date", "hospital_id", "blood_group", TARGET,
        "naive", "moving_average_7d", "exponential_smoothing",
    ]
    predictions = df.loc[test_mask, prediction_columns].copy()

    # Attach ML predictions to the same date/group rows.
    ml_predictions = test[GROUPS + ["date"]].copy()
    ml_predictions["random_forest"] = np.maximum(
        rf.predict(test_x), 0
    )
    ml_predictions["xgboost"] = np.maximum(
        xgb.predict(test_x), 0
    )

    predictions = predictions.merge(
        ml_predictions[GROUPS + ["date", "random_forest", "xgboost"]],
        on=GROUPS + ["date"],
        how="left",
        validate="one_to_one",
    )

    model_cols = {
        "Naive baseline": "naive",
        "7-day moving average": "moving_average_7d",
        "Exponential smoothing": "exponential_smoothing",
        "Random Forest": "random_forest",
        "XGBoost": "xgboost",
    }

    rows = []
    for model_name, col in model_cols.items():
        result = metrics(predictions[TARGET], predictions[col])
        result["model"] = model_name
        rows.append(result)

    comparison = pd.DataFrame(rows)[
        ["model", "n", "mae", "rmse", "wape_pct"]
    ].sort_values("mae")

    predictions.to_csv(OUTPUT / "test_predictions.csv", index=False)
    comparison.to_csv(OUTPUT / "model_comparison.csv", index=False)

    print(f"Dataset rows: {len(df):,}")
    print(f"Test period: {TEST_START.date()} to {df['date'].max().date()}")
    print(f"Saved predictions: {OUTPUT / 'test_predictions.csv'}")
    print(f"Saved comparison: {OUTPUT / 'model_comparison.csv'}")
    print("\nModel comparison (sorted by MAE):")
    print(comparison.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
