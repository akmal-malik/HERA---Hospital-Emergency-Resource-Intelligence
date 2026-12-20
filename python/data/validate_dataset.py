"""
HERA ◆ Synthetic Blood Bank Dataset Validator

Validates the generated historical dataset before it is used
for analytics, forecasting, or database loading.
"""

from pathlib import Path

import pandas as pd

from python.utils.config import (
    BLOOD_GROUP_FACTORS,
    END_DATE,
    EXPECTED_RECORDS,
    HOSPITAL_PROFILES,
    START_DATE,
    SYNTHETIC_OUTPUT_FILE,
)


# ============================================================
# REQUIRED COLUMNS
# ============================================================

REQUIRED_COLUMNS = [
    "date",
    "hospital_id",
    "hospital_type",
    "blood_group",
    "opening_stock",
    "units_received",
    "units_requested",
    "units_transfused",
    "unfulfilled_demand",
    "emergency_requests",
    "units_expired",
    "units_transferred_in",
    "units_transferred_out",
    "closing_stock",
]


# ============================================================
# VALIDATION HELPERS
# ============================================================

def report_pass(message):
    print(f"[PASS] {message}")


def report_fail(message):
    print(f"[FAIL] {message}")


# ============================================================
# LOAD DATA
# ============================================================

def load_dataset():

    path = Path(SYNTHETIC_OUTPUT_FILE)

    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    return pd.read_csv(path)


# ============================================================
# COLUMN VALIDATION
# ============================================================

def validate_columns(df):

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        report_fail(
            f"Missing columns: {missing_columns}"
        )
        return False

    report_pass("All required columns exist.")

    return True


# ============================================================
# ROW COUNT
# ============================================================

def validate_row_count(df):

    if len(df) != EXPECTED_RECORDS:
        report_fail(
            f"Expected {EXPECTED_RECORDS:,} rows, "
            f"found {len(df):,}."
        )
        return False

    report_pass(
        f"Row count is correct: {len(df):,}."
    )

    return True


# ============================================================
# DATE VALIDATION
# ============================================================

def validate_dates(df):

    dates = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    if dates.isna().any():
        report_fail(
            "Invalid or missing dates detected."
        )
        return False

    minimum_date = dates.min().date()
    maximum_date = dates.max().date()

    if minimum_date != START_DATE:
        report_fail(
            f"Expected start date {START_DATE}, "
            f"found {minimum_date}."
        )
        return False

    if maximum_date != END_DATE:
        report_fail(
            f"Expected end date {END_DATE}, "
            f"found {maximum_date}."
        )
        return False

    report_pass(
        f"Date range is correct: "
        f"{minimum_date} → {maximum_date}."
    )

    return True


# ============================================================
# HOSPITAL VALIDATION
# ============================================================

def validate_hospitals(df):

    valid_hospitals = set(
        HOSPITAL_PROFILES.keys()
    )

    actual_hospitals = set(
        df["hospital_id"].unique()
    )

    if actual_hospitals != valid_hospitals:
        report_fail(
            f"Hospital IDs are incorrect. "
            f"Expected {valid_hospitals}, "
            f"found {actual_hospitals}."
        )
        return False

    if df["hospital_id"].nunique() != 5:
        report_fail(
            "Expected exactly 5 hospitals."
        )
        return False

    report_pass(
        "Hospital IDs and hospital count are valid."
    )

    return True


# ============================================================
# BLOOD GROUP VALIDATION
# ============================================================

def validate_blood_groups(df):

    valid_groups = set(
        BLOOD_GROUP_FACTORS.keys()
    )

    actual_groups = set(
        df["blood_group"].unique()
    )

    if actual_groups != valid_groups:
        report_fail(
            f"Blood groups are incorrect. "
            f"Expected {valid_groups}, "
            f"found {actual_groups}."
        )
        return False

    if df["blood_group"].nunique() != 8:
        report_fail(
            "Expected exactly 8 blood groups."
        )
        return False

    report_pass(
        "Blood groups and blood-group count are valid."
    )

    return True


# ============================================================
# DUPLICATE VALIDATION
# ============================================================

def validate_duplicates(df):

    duplicates = df.duplicated(
        subset=[
            "date",
            "hospital_id",
            "blood_group",
        ]
    )

    duplicate_count = duplicates.sum()

    if duplicate_count > 0:
        report_fail(
            f"Found {duplicate_count} duplicate "
            f"hospital/date/blood-group records."
        )
        return False

    report_pass(
        "No duplicate hospital/date/blood-group records."
    )

    return True


# ============================================================
# MISSING VALUE VALIDATION
# ============================================================

def validate_missing_values(df):

    missing = df[REQUIRED_COLUMNS].isna().sum()

    missing_total = missing.sum()

    if missing_total > 0:
        report_fail(
            f"Found {missing_total} missing values."
        )

        print(
            missing[missing > 0]
        )

        return False

    report_pass(
        "No missing values in required columns."
    )

    return True


# ============================================================
# NON-NEGATIVE VALUE VALIDATION
# ============================================================

def validate_non_negative_values(df):

    numeric_columns = [
        "opening_stock",
        "units_received",
        "units_requested",
        "units_transfused",
        "unfulfilled_demand",
        "emergency_requests",
        "units_expired",
        "units_transferred_in",
        "units_transferred_out",
        "closing_stock",
    ]

    negative_values = (
        df[numeric_columns] < 0
    ).sum().sum()

    if negative_values > 0:
        report_fail(
            f"Found {negative_values} negative "
            f"inventory/demand values."
        )
        return False

    report_pass(
        "All inventory and demand values are non-negative."
    )

    return True


# ============================================================
# DEMAND VALIDATION
# ============================================================

def validate_demand_relationships(df):

    expected_unfulfilled = (
        df["units_requested"]
        - df["units_transfused"]
    )

    invalid_unfulfilled = (
        df["unfulfilled_demand"]
        != expected_unfulfilled
    ).sum()

    if invalid_unfulfilled > 0:
        report_fail(
            f"Found {invalid_unfulfilled} rows "
            f"with incorrect unfulfilled demand."
        )
        return False

    if (
        df["units_transfused"]
        > df["units_requested"]
    ).any():

        report_fail(
            "Found rows where transfusions exceed "
            "requested demand."
        )
        return False

    if (
        df["emergency_requests"]
        > df["units_requested"]
    ).any():

        report_fail(
            "Found rows where emergency requests "
            "exceed total requested demand."
        )
        return False

    report_pass(
        "Demand relationships are mathematically valid."
    )

    return True


# ============================================================
# INVENTORY BALANCE VALIDATION
# ============================================================

def validate_inventory_balance(df):

    calculated_closing = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
        - df["units_transfused"]
        - df["units_expired"]
        - df["units_transferred_out"]
    )

    invalid_rows = (
        calculated_closing
        != df["closing_stock"]
    ).sum()

    if invalid_rows > 0:
        report_fail(
            f"Found {invalid_rows} rows "
            f"with incorrect closing stock."
        )
        return False

    report_pass(
        "Inventory balance equation is valid."
    )

    return True


# ============================================================
# STOCK CONTINUITY
# ============================================================

def validate_stock_continuity(df):

    data = df.copy()

    data["date"] = pd.to_datetime(
        data["date"]
    )

    data = data.sort_values(
        [
            "hospital_id",
            "blood_group",
            "date",
        ]
    )

    expected_opening = (
        data
        .groupby(
            [
                "hospital_id",
                "blood_group",
            ]
        )["closing_stock"]
        .shift(1)
    )

    # First record for each hospital/group has
    # an independently initialized opening stock.
    comparison_mask = expected_opening.notna()

    invalid_rows = (
        data.loc[comparison_mask, "opening_stock"]
        != expected_opening[comparison_mask]
    ).sum()

    if invalid_rows > 0:
        report_fail(
            f"Found {invalid_rows} rows "
            f"with broken stock continuity."
        )
        return False

    report_pass(
        "Opening stock correctly follows "
        "the previous day's closing stock."
    )

    return True


# ============================================================
# TRANSFER VALIDATION
# ============================================================

def validate_transfer_balance(df):

    total_in = df[
        "units_transferred_in"
    ].sum()

    total_out = df[
        "units_transferred_out"
    ].sum()

    if total_in != total_out:
        report_fail(
            f"Transfer imbalance detected: "
            f"in={total_in}, out={total_out}."
        )
        return False

    report_pass(
        f"Transfer quantities are conserved: "
        f"{total_in} units."
    )

    return True


# ============================================================
# VALIDATION SUMMARY
# ============================================================

def validate_dataset():

    print("=" * 60)
    print("HERA SYNTHETIC DATASET VALIDATION")
    print("=" * 60)

    df = load_dataset()

    print()
    print(
        f"Dataset loaded: {len(df):,} rows"
    )

    checks = [
        validate_columns,
        validate_row_count,
        validate_dates,
        validate_hospitals,
        validate_blood_groups,
        validate_duplicates,
        validate_missing_values,
        validate_non_negative_values,
        validate_demand_relationships,
        validate_inventory_balance,
        validate_stock_continuity,
        validate_transfer_balance,
    ]

    results = []

    for check in checks:

        try:
            results.append(
                check(df)
            )

        except Exception as error:

            report_fail(
                f"{check.__name__} crashed: {error}"
            )

            results.append(False)

    print()
    print("=" * 60)

    if all(results):

        print(
            "ALL VALIDATION CHECKS PASSED"
        )

        print("=" * 60)

        return True

    print(
        "DATASET VALIDATION FAILED"
    )

    print("=" * 60)

    return False


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    success = validate_dataset()

    if not success:
        raise SystemExit(1)