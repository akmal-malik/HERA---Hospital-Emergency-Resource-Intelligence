"""
HERA ◆ Blood Bank Intelligence Dashboard

Creates analytical visualizations from the processed
synthetic blood-bank historical dataset.

All data is synthetic.
"""

import os

import matplotlib.pyplot as plt
import pandas as pd

from python.utils.config import PROCESSED_OUTPUT_FILE


# ============================================================
# Configuration
# ============================================================

OUTPUT_DIR = "dashboard/eda"


# ============================================================
# Data loading
# ============================================================

def load_data():
    """Load and prepare the processed dataset."""

    df = pd.read_csv(PROCESSED_OUTPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    return df


# ============================================================
# Utility
# ============================================================

def save_figure(filename):
    """Save the current matplotlib figure."""

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    plt.tight_layout()

    plt.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()

    print(f"Saved: {path}")


# ============================================================
# 1. Blood group demand
# ============================================================

def plot_blood_group_demand(df):

    summary = (
        df.groupby("blood_group")["units_requested"]
        .sum()
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(10, 6))

    plt.bar(
        summary.index,
        summary.values
    )

    plt.title("Annual Blood Demand by Blood Group")
    plt.xlabel("Blood Group")
    plt.ylabel("Units Requested")

    save_figure(
        "01_blood_group_demand.png"
    )


# ============================================================
# 2. Hospital demand
# ============================================================

def plot_hospital_demand(df):

    summary = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )["units_requested"]
        .sum()
        .sort_values(ascending=False)
    )

    labels = [
        f"H{hospital_id} - {hospital_type}"
        for hospital_id, hospital_type in summary.index
    ]

    plt.figure(figsize=(10, 6))

    plt.bar(
        labels,
        summary.values
    )

    plt.title("Annual Blood Demand by Hospital")
    plt.xlabel("Hospital")
    plt.ylabel("Units Requested")

    plt.xticks(
        rotation=25,
        ha="right"
    )

    save_figure(
        "02_hospital_demand.png"
    )


# ============================================================
# 3. Shortage rate by blood group
# ============================================================

def plot_shortage_rate(df):

    summary = (
        df.groupby("blood_group")
        .agg(
            requested=("units_requested", "sum"),
            unfulfilled=("unfulfilled_demand", "sum")
        )
    )

    summary["shortage_rate"] = (
        summary["unfulfilled"]
        / summary["requested"]
    )

    summary = summary.sort_values(
        "shortage_rate",
        ascending=False
    )

    plt.figure(figsize=(10, 6))

    plt.bar(
        summary.index,
        summary["shortage_rate"] * 100
    )

    plt.title("Shortage Rate by Blood Group")
    plt.xlabel("Blood Group")
    plt.ylabel("Shortage Rate (%)")

    save_figure(
        "03_shortage_rate_by_blood_group.png"
    )


# ============================================================
# 4. Emergency demand by hospital
# ============================================================

def plot_emergency_demand(df):

    summary = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )["emergency_requests"]
        .sum()
        .sort_values(ascending=False)
    )

    labels = [
        f"H{hospital_id} - {hospital_type}"
        for hospital_id, hospital_type in summary.index
    ]

    plt.figure(figsize=(10, 6))

    plt.bar(
        labels,
        summary.values
    )

    plt.title("Emergency Blood Requests by Hospital")
    plt.xlabel("Hospital")
    plt.ylabel("Emergency Requests")

    plt.xticks(
        rotation=25,
        ha="right"
    )

    save_figure(
        "04_emergency_demand_by_hospital.png"
    )


# ============================================================
# 5. Stock coverage
# ============================================================

def plot_stock_coverage(df):

    summary = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )["stock_coverage_days"]
        .mean()
        .sort_values(ascending=False)
    )

    labels = [
        f"H{hospital_id} - {hospital_type}"
        for hospital_id, hospital_type in summary.index
    ]

    plt.figure(figsize=(10, 6))

    plt.bar(
        labels,
        summary.values
    )

    plt.axhline(
        7,
        linestyle="--",
        label="7-day reference"
    )

    plt.title("Average Stock Coverage by Hospital")
    plt.xlabel("Hospital")
    plt.ylabel("Coverage (Days)")

    plt.xticks(
        rotation=25,
        ha="right"
    )

    plt.legend()

    save_figure(
        "05_stock_coverage_by_hospital.png"
    )


# ============================================================
# 6. Expiry by blood group
# ============================================================

def plot_expiry(df):

    summary = (
        df.groupby("blood_group")["units_expired"]
        .sum()
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(10, 6))

    plt.bar(
        summary.index,
        summary.values
    )

    plt.title("Expired Blood Units by Blood Group")
    plt.xlabel("Blood Group")
    plt.ylabel("Expired Units")

    save_figure(
        "06_expiry_by_blood_group.png"
    )


# ============================================================
# 7. Weekly demand pattern
# ============================================================

def plot_weekly_demand(df):

    order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    summary = (
        df.groupby("day_of_week")["units_requested"]
        .mean()
        .reindex(order)
    )

    plt.figure(figsize=(10, 6))

    plt.plot(
        summary.index,
        summary.values,
        marker="o"
    )

    plt.title("Average Daily Blood Demand by Weekday")
    plt.xlabel("Day of Week")
    plt.ylabel("Average Units Requested")

    plt.xticks(
        rotation=25
    )

    save_figure(
        "07_weekly_demand_pattern.png"
    )


# ============================================================
# 8. Monthly demand
# ============================================================

def plot_monthly_demand(df):

    summary = (
        df.groupby("month")["units_requested"]
        .sum()
    )

    month_names = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec"
    ]

    plt.figure(figsize=(11, 6))

    plt.plot(
        month_names,
        summary.values,
        marker="o"
    )

    plt.title("Monthly Blood Demand")
    plt.xlabel("Month")
    plt.ylabel("Units Requested")

    save_figure(
        "08_monthly_demand.png"
    )


# ============================================================
# 9. Shortage vs expiry
# ============================================================

def plot_shortage_vs_expiry(df):

    summary = (
        df.groupby("blood_group")
        .agg(
            shortage=("unfulfilled_demand", "sum"),
            expired=("units_expired", "sum")
        )
    )

    plt.figure(figsize=(10, 6))

    plt.scatter(
        summary["shortage"],
        summary["expired"]
    )

    for blood_group, row in summary.iterrows():

        plt.annotate(
            blood_group,
            (
                row["shortage"],
                row["expired"]
            )
        )

    plt.title(
        "Shortage vs Expiry by Blood Group"
    )

    plt.xlabel("Unfulfilled Demand")
    plt.ylabel("Expired Units")

    save_figure(
        "09_shortage_vs_expiry.png"
    )


# ============================================================
# 10. Demand over time
# ============================================================

def plot_demand_over_time(df):

    daily = (
        df.groupby("date")["units_requested"]
        .sum()
    )

    rolling = (
        daily
        .rolling(7)
        .mean()
    )

    plt.figure(figsize=(13, 6))

    plt.plot(
        daily.index,
        daily.values,
        alpha=0.35,
        label="Daily demand"
    )

    plt.plot(
        rolling.index,
        rolling.values,
        label="7-day rolling average"
    )

    plt.title(
        "Daily Blood Demand and 7-Day Trend"
    )

    plt.xlabel("Date")
    plt.ylabel("Units Requested")

    plt.legend()

    save_figure(
        "10_demand_over_time.png"
    )


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 70)
    print("HERA ◆ BLOOD BANK VISUALIZATION")
    print("=" * 70)

    df = load_data()

    print(
        f"\nDataset loaded: {len(df):,} records"
    )

    print(
        f"Creating visualizations in: {OUTPUT_DIR}/"
    )

    plot_blood_group_demand(df)

    plot_hospital_demand(df)

    plot_shortage_rate(df)

    plot_emergency_demand(df)

    plot_stock_coverage(df)

    plot_expiry(df)

    plot_weekly_demand(df)

    plot_monthly_demand(df)

    plot_shortage_vs_expiry(df)

    plot_demand_over_time(df)

    print("\n" + "=" * 70)
    print("VISUALIZATION COMPLETE")
    print("=" * 70)

    print(
        f"\n10 charts generated in: {OUTPUT_DIR}/"
    )


if __name__ == "__main__":
    main()