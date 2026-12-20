"""
HERA ◆ Blood Bank Exploratory Data Analysis

Analyzes the processed synthetic blood-bank dataset to identify:
- Demand patterns
- Hospital utilization
- Blood-group demand
- Emergency demand
- Shortages
- Overstock
- Expiry/wastage
- Stock coverage
- Transfer activity
- Time-based patterns

All data is synthetic.
"""

import pandas as pd

from python.utils.config import PROCESSED_OUTPUT_FILE


def load_data():
    """Load and prepare the processed dataset."""

    df = pd.read_csv(PROCESSED_OUTPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    return df


def analyze_overview(df):
    """Display basic dataset overview."""

    print("\n" + "=" * 70)
    print("1. DATASET OVERVIEW")
    print("=" * 70)

    print(f"Records              : {len(df):,}")
    print(f"Hospitals            : {df['hospital_id'].nunique()}")
    print(f"Blood groups         : {df['blood_group'].nunique()}")
    print(f"Date range           : {df['date'].min().date()} → {df['date'].max().date()}")
    print(f"Total requested      : {df['units_requested'].sum():,}")
    print(f"Total transfused     : {df['units_transfused'].sum():,}")
    print(f"Total unfulfilled    : {df['unfulfilled_demand'].sum():,}")
    print(f"Total expired        : {df['units_expired'].sum():,}")
    print(f"Total emergency      : {df['emergency_requests'].sum():,}")
    print(f"Total transferred in : {df['units_transferred_in'].sum():,}")
    print(f"Total transferred out: {df['units_transferred_out'].sum():,}")


def analyze_blood_groups(df):
    """Analyze demand and inventory by blood group."""

    print("\n" + "=" * 70)
    print("2. BLOOD GROUP DEMAND ANALYSIS")
    print("=" * 70)

    summary = (
        df.groupby("blood_group")
        .agg(
            requested=("units_requested", "sum"),
            transfused=("units_transfused", "sum"),
            unfulfilled=("unfulfilled_demand", "sum"),
            expired=("units_expired", "sum"),
            emergency=("emergency_requests", "sum"),
            avg_stock=("closing_stock", "mean"),
        )
        .sort_values("requested", ascending=False)
    )

    summary["fulfillment_rate"] = (
        summary["transfused"]
        / summary["requested"]
    )

    summary["shortage_rate"] = (
        summary["unfulfilled"]
        / summary["requested"]
    )

    print(
        summary.round(3).to_string()
    )

    print(
        f"\nHighest demand blood group: "
        f"{summary['requested'].idxmax()}"
    )

    print(
        f"Highest unfulfilled demand: "
        f"{summary['unfulfilled'].idxmax()}"
    )

    print(
        f"Highest expiry volume: "
        f"{summary['expired'].idxmax()}"
    )


def analyze_hospitals(df):
    """Analyze hospital-level demand and inventory."""

    print("\n" + "=" * 70)
    print("3. HOSPITAL ANALYSIS")
    print("=" * 70)

    summary = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )
        .agg(
            requested=("units_requested", "sum"),
            transfused=("units_transfused", "sum"),
            unfulfilled=("unfulfilled_demand", "sum"),
            emergency=("emergency_requests", "sum"),
            expired=("units_expired", "sum"),
            avg_stock=("closing_stock", "mean"),
            avg_coverage=("stock_coverage_days", "mean"),
            transfers_in=("units_transferred_in", "sum"),
            transfers_out=("units_transferred_out", "sum"),
        )
        .sort_values("requested", ascending=False)
    )

    summary["fulfillment_rate"] = (
        summary["transfused"]
        / summary["requested"]
    )

    summary["shortage_rate"] = (
        summary["unfulfilled"]
        / summary["requested"]
    )

    print(
        summary.round(3).to_string()
    )

    print(
        f"\nHighest demand hospital: "
        f"{summary['requested'].idxmax()}"
    )

    print(
        f"Highest emergency demand hospital: "
        f"{summary['emergency'].idxmax()}"
    )


def analyze_emergency_demand(df):
    """Analyze emergency demand patterns."""

    print("\n" + "=" * 70)
    print("4. EMERGENCY DEMAND ANALYSIS")
    print("=" * 70)

    hospital_emergency = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )
        .agg(
            emergency_requests=("emergency_requests", "sum"),
            total_requests=("units_requested", "sum"),
        )
    )

    hospital_emergency["emergency_ratio"] = (
        hospital_emergency["emergency_requests"]
        / hospital_emergency["total_requests"]
    )

    print(
        hospital_emergency
        .sort_values("emergency_ratio", ascending=False)
        .round(4)
        .to_string()
    )

    print(
        "\nHighest emergency-demand ratio: "
        f"{hospital_emergency['emergency_ratio'].idxmax()}"
    )


def analyze_shortages(df):
    """Analyze shortage and unfulfilled demand."""

    print("\n" + "=" * 70)
    print("5. SHORTAGE ANALYSIS")
    print("=" * 70)

    total_requested = df["units_requested"].sum()
    total_unfulfilled = df["unfulfilled_demand"].sum()

    overall_shortage_rate = (
        total_unfulfilled / total_requested
    )

    print(f"Total requested demand : {total_requested:,}")
    print(f"Total unfulfilled      : {total_unfulfilled:,}")
    print(
        f"Overall shortage rate  : "
        f"{overall_shortage_rate:.2%}"
    )

    shortage_records = df[
        df["unfulfilled_demand"] > 0
    ]

    print(
        f"Days with shortage     : "
        f"{len(shortage_records):,}"
    )

    if not shortage_records.empty:

        print("\nBlood groups with highest shortage volume:")

        shortage_by_group = (
            shortage_records
            .groupby("blood_group")["unfulfilled_demand"]
            .sum()
            .sort_values(ascending=False)
        )

        print(
            shortage_by_group.to_string()
        )

        print("\nHospitals with highest shortage volume:")

        shortage_by_hospital = (
            shortage_records
            .groupby(
                ["hospital_id", "hospital_type"]
            )["unfulfilled_demand"]
            .sum()
            .sort_values(ascending=False)
        )

        print(
            shortage_by_hospital.to_string()
        )


def analyze_overstock(df):
    """Analyze unusually high inventory coverage."""

    print("\n" + "=" * 70)
    print("6. OVERSTOCK ANALYSIS")
    print("=" * 70)

    high_coverage = df[
        df["stock_coverage_days"] > 14
    ]

    print(
        f"Records with >14 days coverage: "
        f"{len(high_coverage):,}"
    )

    if not high_coverage.empty:

        print("\nHigh-coverage records by hospital:")

        hospital_overstock = (
            high_coverage
            .groupby(
                ["hospital_id", "hospital_type"]
            )
            .size()
            .sort_values(ascending=False)
        )

        print(
            hospital_overstock.to_string()
        )

        print("\nHigh-coverage records by blood group:")

        group_overstock = (
            high_coverage
            .groupby("blood_group")
            .size()
            .sort_values(ascending=False)
        )

        print(
            group_overstock.to_string()
        )

        print(
            f"\nMaximum stock coverage observed: "
            f"{df['stock_coverage_days'].max():.2f} days"
        )


def analyze_expiry(df):
    """Analyze blood expiry and potential wastage."""

    print("\n" + "=" * 70)
    print("7. EXPIRY / WASTAGE ANALYSIS")
    print("=" * 70)

    total_expired = df["units_expired"].sum()

    total_available = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
    ).sum()

    expiry_rate = (
        total_expired / total_available
        if total_available > 0
        else 0
    )

    print(f"Total expired units : {total_expired:,}")
    print(f"Aggregate expiry rate: {expiry_rate:.2%}")

    print("\nExpiry by blood group:")

    expiry_by_group = (
        df.groupby("blood_group")
        .agg(
            expired=("units_expired", "sum"),
            avg_expiry_rate=("expiry_rate", "mean"),
        )
        .sort_values("expired", ascending=False)
    )

    print(
        expiry_by_group.round(4).to_string()
    )

    print("\nExpiry by hospital:")

    expiry_by_hospital = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )
        .agg(
            expired=("units_expired", "sum"),
            avg_expiry_rate=("expiry_rate", "mean"),
        )
        .sort_values("expired", ascending=False)
    )

    print(
        expiry_by_hospital.round(4).to_string()
    )


def analyze_transfers(df):
    """Analyze inter-hospital transfer activity."""

    print("\n" + "=" * 70)
    print("8. INTER-HOSPITAL TRANSFER ANALYSIS")
    print("=" * 70)

    total_in = df["units_transferred_in"].sum()
    total_out = df["units_transferred_out"].sum()

    print(f"Total transferred in : {total_in:,}")
    print(f"Total transferred out: {total_out:,}")

    print(
        f"Transfer conservation: "
        f"{'PASS' if total_in == total_out else 'FAIL'}"
    )

    print("\nTransfers by hospital:")

    transfer_summary = (
        df.groupby(
            ["hospital_id", "hospital_type"]
        )
        .agg(
            transfers_in=("units_transferred_in", "sum"),
            transfers_out=("units_transferred_out", "sum"),
        )
    )

    transfer_summary["net_transfer"] = (
        transfer_summary["transfers_in"]
        - transfer_summary["transfers_out"]
    )

    print(
        transfer_summary
        .sort_values("net_transfer", ascending=False)
        .to_string()
    )


def analyze_weekly_pattern(df):
    """Analyze demand by day of week."""

    print("\n" + "=" * 70)
    print("9. WEEKLY DEMAND PATTERN")
    print("=" * 70)

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    weekly = (
        df.groupby("day_of_week")
        .agg(
            total_demand=("units_requested", "sum"),
            average_demand=("units_requested", "mean"),
            emergency_demand=("emergency_requests", "sum"),
        )
        .reindex(weekday_order)
    )

    print(
        weekly.round(3).to_string()
    )

    print(
        f"\nHighest average-demand day: "
        f"{weekly['average_demand'].idxmax()}"
    )

    print(
        f"Lowest average-demand day: "
        f"{weekly['average_demand'].idxmin()}"
    )


def analyze_monthly_pattern(df):
    """Analyze monthly demand."""

    print("\n" + "=" * 70)
    print("10. MONTHLY DEMAND PATTERN")
    print("=" * 70)

    monthly = (
        df.groupby("month")
        .agg(
            total_demand=("units_requested", "sum"),
            average_demand=("units_requested", "mean"),
            unfulfilled=("unfulfilled_demand", "sum"),
            expired=("units_expired", "sum"),
            emergency=("emergency_requests", "sum"),
        )
    )

    print(
        monthly.round(3).to_string()
    )

    print(
        f"\nHighest-demand month: "
        f"{monthly['total_demand'].idxmax()}"
    )

    print(
        f"Lowest-demand month: "
        f"{monthly['total_demand'].idxmin()}"
    )


def main():
    """Run complete EDA."""

    print("=" * 70)
    print("HERA ◆ BLOOD BANK EXPLORATORY DATA ANALYSIS")
    print("=" * 70)

    df = load_data()

    analyze_overview(df)
    analyze_blood_groups(df)
    analyze_hospitals(df)
    analyze_emergency_demand(df)
    analyze_shortages(df)
    analyze_overstock(df)
    analyze_expiry(df)
    analyze_transfers(df)
    analyze_weekly_pattern(df)
    analyze_monthly_pattern(df)

    print("\n" + "=" * 70)
    print("EDA COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()