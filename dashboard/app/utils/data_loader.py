
from pathlib import Path

import pandas as pd


# HERA project root:
# HERA/dashboard/app/utils/data_loader.py
PROJECT_ROOT = Path(__file__).resolve().parents[3]


DATA_PATHS = {
    "blood_history": (
        "data/processed/blood_bank_history_2025_processed.csv"
    ),
    "rolling_predictions": (
        "dashboard/rolling_monthly_validation/rolling_predictions.csv"
    ),
    "monthly_forecast_metrics": (
        "dashboard/rolling_monthly_validation/monthly_model_comparison.csv"
    ),
    "overall_forecast_metrics": (
        "dashboard/rolling_monthly_validation/overall_model_comparison.csv"
    ),
    "operational_risk": (
        "dashboard/day15_operational_risk/forecast_errors_by_operational_risk.csv"
    ),
    "operational_summary": (
        "dashboard/day15_operational_risk/overall_forecast_performance.csv"
    ),
    "high_risk_cases": (
        "dashboard/day15_operational_risk/rf_underforecast_unfulfilled_demand_cases.csv"
    ),
}


def get_project_root() -> Path:
    """Return the root directory of the HERA project."""
    return PROJECT_ROOT


def get_data_path(name: str) -> Path:
    """Resolve a registered data source to an absolute path."""
    if name not in DATA_PATHS:
        raise KeyError(f"Unknown HERA data source: {name}")

    return PROJECT_ROOT / DATA_PATHS[name]


def source_status() -> pd.DataFrame:
    """Report whether each registered data source exists."""
    rows = []

    for name, relative_path in DATA_PATHS.items():
        path = PROJECT_ROOT / relative_path

        rows.append({
            "source": name,
            "exists": path.is_file(),
            "path": str(path),
        })

    return pd.DataFrame(rows)


def load_csv(name: str, parse_dates=None) -> pd.DataFrame:
    """
    Load a registered CSV source.

    Returns an empty DataFrame if the file is missing.
    The dashboard can use source_status() to explain why.
    """
    path = get_data_path(name)

    if not path.is_file():
        return pd.DataFrame()

    return pd.read_csv(path, parse_dates=parse_dates or [])


def load_blood_history() -> pd.DataFrame:
    """Load the processed 2025 blood-bank history."""
    return load_csv("blood_history", parse_dates=["date"])


def load_rolling_predictions() -> pd.DataFrame:
    """Load chronological out-of-month forecasting predictions."""
    return load_csv(
        "rolling_predictions",
        parse_dates=["date"],
    )


def load_monthly_forecast_metrics() -> pd.DataFrame:
    """Load forecasting metrics for each validation month."""
    return load_csv("monthly_forecast_metrics")


def load_overall_forecast_metrics() -> pd.DataFrame:
    """Load pooled forecasting model comparisons."""
    return load_csv("overall_forecast_metrics")


def load_operational_risk() -> pd.DataFrame:
    """Load forecasting error comparisons by operational risk."""
    return load_csv("operational_risk")


def load_operational_summary() -> pd.DataFrame:
    """Load overall forecasting performance from Day 15."""
    return load_csv("operational_summary")


def load_high_risk_cases() -> pd.DataFrame:
    """Load cases with RF underforecasting and unfulfilled demand."""
    return load_csv("high_risk_cases")
