import pandas as pd
import numpy as np
from pathlib import Path

PREDICTIONS_FILE = Path(
    "dashboard/forecasting_comparison/test_predictions.csv"
)
HISTORY_FILE = Path(
    "data/processed/blood_bank_history_2025_processed.csv"
)
OUTPUT_DIR = Path("dashboard/day13_hybrid_forecasting")

GROUP_COLS = ["hospital_id", "blood_group"]
ACTUAL = "units_requested"

MA = "moving_average_7d"
RF = "random_forest"

# Exploratory thresholds, defined before examining the results.
THRESHOLDS = [0.5, 1.0, 1.5]


def calculate_metrics(frame, prediction_column):
    actual = frame[ACTUAL].astype(float)
    predicted = frame[prediction_column].astype(float)

    error = predicted - actual
    absolute_error = error.abs()
    total_actual = actual.sum()

    underforecast = predicted < actual
    overforecast = predicted > actual

    return {
        "n": len(frame),
        "mae": absolute_error.mean(),
        "rmse": np.sqrt(np.mean(error ** 2)),
        "wape_pct": (
            absolute_error.sum() / total_actual * 100
            if total_actual > 0 else np.nan
        ),
        "mean_signed_error": error.mean(),
        "underforecast_rate_pct": underforecast.mean() * 100,
        "overforecast_rate_pct": overforecast.mean() * 100,
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for path in [PREDICTIONS_FILE, HISTORY_FILE]:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

    predictions = pd.read_csv(
        PREDICTIONS_FILE, parse_dates=["date"]
    )
    history = pd.read_csv(
        HISTORY_FILE, parse_dates=["date"]
    )

    required_predictions = {
        "date", *GROUP_COLS, ACTUAL, MA, RF
    }
    required_history = {
        "date", *GROUP_COLS, ACTUAL
    }

    if missing := required_predictions - set(predictions.columns):
        raise ValueError(
            f"Missing prediction columns: {sorted(missing)}"
        )

    if missing := required_history - set(history.columns):
        raise ValueError(
            f"Missing history columns: {sorted(missing)}"
        )

    if predictions.empty or history.empty:
        raise ValueError("Input data cannot be empty.")

    keys = ["date", *GROUP_COLS]

    if predictions.duplicated(keys).any():
        raise ValueError("Duplicate prediction rows detected.")

    if history.duplicated(keys).any():
        raise ValueError("Duplicate historical rows detected.")

    if predictions[[MA, RF]].isna().any().any():
        raise ValueError("Missing model predictions detected.")

    # Build all signals using past observations only.
    history = history.sort_values(
        GROUP_COLS + ["date"]
    ).copy()

    grouped = history.groupby(
        GROUP_COLS, sort=False
    )[ACTUAL]

    # Demand on the immediately preceding day.
    history["lag_1_demand"] = grouped.shift(1)

    # Baseline window ends two days before the target date.
    # This allows us to compare yesterday's demand with
    # the earlier seven-day history.
    history["signal_mean"] = grouped.transform(
        lambda s: s.shift(2).rolling(
            window=7, min_periods=7
        ).mean()
    )

    history["signal_std"] = grouped.transform(
        lambda s: s.shift(2).rolling(
            window=7, min_periods=7
        ).std()
    )

    # Retrospective spike label for evaluation only.
    # This label must never decide which forecast is selected.
    history["spike_mean"] = grouped.transform(
        lambda s: s.shift(1).rolling(
            window=7, min_periods=3
        ).mean()
    )

    history["spike_std"] = grouped.transform(
        lambda s: s.shift(1).rolling(
            window=7, min_periods=3
        ).std()
    )

    history["is_spike"] = (
        history["spike_std"].notna()
        & (
            history[ACTUAL]
            > history["spike_mean"] + 2 * history["spike_std"]
        )
    )

    signals = history[
        keys + [
            "lag_1_demand",
            "signal_mean",
            "signal_std",
            "is_spike",
        ]
    ]

    df = predictions.merge(
        signals,
        on=keys,
        how="left",
        validate="one_to_one",
    )

    if df["is_spike"].isna().any():
        raise ValueError(
            "Some predictions could not be matched to history."
        )

    df["is_spike"] = df["is_spike"].astype(bool)

    # Test several past-only switching rules.
    # If yesterday was unusually high compared with the
    # preceding seven days, select Random Forest.
    for threshold in THRESHOLDS:
        rule_name = f"hybrid_{threshold:.1f}std"

        signal_available = (
            df["lag_1_demand"].notna()
            & df["signal_mean"].notna()
            & df["signal_std"].notna()
        )

        use_rf = (
            signal_available
            & (
                df["lag_1_demand"]
                > df["signal_mean"]
                + threshold * df["signal_std"]
            )
        )

        # Fall back to moving average if history is insufficient.
        df[rule_name] = np.where(
            use_rf,
            df[RF],
            df[MA],
        )

        df[f"{rule_name}_used_rf"] = use_rf

    model_columns = {
        "7-day moving average": MA,
        "Random Forest": RF,
        **{
            f"Hybrid ({threshold:.1f} SD)": (
                f"hybrid_{threshold:.1f}std"
            )
            for threshold in THRESHOLDS
        },
    }

    # Evaluate overall performance and retrospective spike groups.
    rows = []

    conditions = {
        "All observations": df,
        "Spike": df[df["is_spike"]],
        "Non-spike": df[~df["is_spike"]],
    }

    for condition, subset in conditions.items():
        for model_name, column in model_columns.items():
            row = {
                "model": model_name,
                "condition": condition,
            }
            row.update(calculate_metrics(subset, column))
            rows.append(row)

    comparison = pd.DataFrame(rows)
    comparison.to_csv(
        OUTPUT_DIR / "hybrid_model_comparison.csv",
        index=False,
    )

    # Show how frequently each hybrid selected Random Forest.
    selection_rows = []

    for threshold in THRESHOLDS:
        rule_name = f"hybrid_{threshold:.1f}std"
        selected = df[f"{rule_name}_used_rf"]

        selection_rows.append({
            "threshold_std": threshold,
            "observations": len(df),
            "random_forest_selected": int(selected.sum()),
            "moving_average_selected": int((~selected).sum()),
            "random_forest_selection_pct": selected.mean() * 100,
        })

    selection_summary = pd.DataFrame(selection_rows)
    selection_summary.to_csv(
        OUTPUT_DIR / "hybrid_selection_summary.csv",
        index=False,
    )

    df.to_csv(
        OUTPUT_DIR / "hybrid_detailed_predictions.csv",
        index=False,
    )

    print("\nHERA Day 13: Hybrid Forecasting")
    print("=" * 72)
    print(f"Test observations: {len(df)}")
    print(f"Retrospective spike observations: {int(df['is_spike'].sum())}")

    print("\nModel comparison:")
    print(
        comparison[
            [
                "model", "condition", "n", "mae", "rmse",
                "wape_pct", "mean_signed_error",
                "underforecast_rate_pct",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nHybrid model selection:")
    print(selection_summary.round(2).to_string(index=False))

    print(f"\nResults saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()