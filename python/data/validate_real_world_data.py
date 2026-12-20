from pathlib import Path
import sys
import pandas as pd

# Run from the HERA project root:
# python python/data/validate_real_world_data.py

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "real_world"

FILES = {
    "components": DATA_DIR / "india_blood_demand_supply_by_component.csv",
    "specialties": DATA_DIR / "india_blood_demand_by_specialty.csv",
    "summary": DATA_DIR / "india_blood_study_summary.csv",
}

errors = []
passed = 0


def check(condition, message):
    global passed
    if condition:
        passed += 1
        print(f"PASS: {message}")
    else:
        errors.append(message)
        print(f"FAIL: {message}")


def load_csv(label, path):
    if not path.exists():
        check(False, f"{label} file exists: {path}")
        return None

    try:
        df = pd.read_csv(path)
        print(f"\nLoaded {label}: {len(df)} rows")
        return df
    except Exception as exc:
        check(False, f"{label} CSV can be read: {exc}")
        return None


def check_columns(df, required, label):
    if df is not None:
        missing = set(required) - set(df.columns)
        check(not missing, f"{label} has all required columns"
              if not missing else f"{label} missing columns: {sorted(missing)}")


def check_numeric(df, column, label, minimum=0, maximum=None):
    if df is None or column not in df.columns:
        return

    values = pd.to_numeric(df[column], errors="coerce")
    check(values.notna().all(), f"{label}: {column} contains numeric values")

    in_range = values.ge(minimum)
    if maximum is not None:
        in_range &= values.le(maximum)

    check(in_range.all(), f"{label}: {column} is within the valid range")


print("=" * 60)
print("HERA — REAL-WORLD DATA VALIDATION")
print("=" * 60)

components = load_csv("Component demand/supply", FILES["components"])
specialties = load_csv("Demand by specialty", FILES["specialties"])
summary = load_csv("Study summary", FILES["summary"])

# 1. Check expected schema.
check_columns(
    components,
    [
        "component",
        "reported_national_demand_million_units",
        "reported_supply_as_percent_of_demand",
        "reported_utilization_as_percent_of_supply",
        "observation_granularity",
        "value_status",
        "source_url",
        "doi",
    ],
    "Component dataset",
)

check_columns(
    specialties,
    [
        "specialty",
        "reported_national_demand_million_units",
        "reported_share_of_total_demand_percent",
        "observation_granularity",
        "value_status",
        "source_url",
        "doi",
    ],
    "Specialty dataset",
)

check_columns(
    summary,
    ["metric", "value", "unit", "status", "source_url", "doi"],
    "Study summary",
)

# 2. Validate component data.
if components is not None:
    check(len(components) == 5, "Exactly 5 blood-component records exist")

    if "component" in components.columns:
        check(components["component"].notna().all(),
              "Component names are not missing")
        check(components["component"].is_unique,
              "Component names are unique")

    check_numeric(
        components, "reported_national_demand_million_units",
        "Components: demand",
    )
    check_numeric(
        components, "reported_supply_as_percent_of_demand",
        "Components: supply percentage", 0, 100,
    )
    check_numeric(
        components, "reported_utilization_as_percent_of_supply",
        "Components: utilization percentage", 0, 100,
    )

    for column in ("source_url", "doi", "observation_granularity", "value_status"):
        if column in components.columns:
            check(components[column].notna().all(),
                  f"Components: {column} has no missing values")

    if "source_url" in components.columns:
        check(
            components["source_url"].astype(str).str.contains(
                "journals.plos.org"
            ).all(),
            "Component records cite the PLOS ONE study",
        )

    if "doi" in components.columns:
        check(
            components["doi"].astype(str).str.contains(
                "10.1371/journal.pone.0265951"
            ).all(),
            "Component records contain the correct DOI",
        )

    if "observation_granularity" in components.columns:
        check(
            components["observation_granularity"].astype(str)
            .str.contains("annual", case=False).all(),
            "Component observations are labelled as annual estimates",
        )

# 3. Validate specialty data.
if specialties is not None:
    check(len(specialties) == 4, "Exactly 4 specialty records exist")

    if "specialty" in specialties.columns:
        check(specialties["specialty"].notna().all(),
              "Specialty names are not missing")
        check(specialties["specialty"].is_unique,
              "Specialty names are unique")

    check_numeric(
        specialties, "reported_national_demand_million_units",
        "Specialties: demand",
    )
    check_numeric(
        specialties, "reported_share_of_total_demand_percent",
        "Specialties: demand share", 0, 100,
    )

    for column in ("source_url", "doi", "observation_granularity", "value_status"):
        if column in specialties.columns:
            check(specialties[column].notna().all(),
                  f"Specialties: {column} has no missing values")

    if "source_url" in specialties.columns:
        check(
            specialties["source_url"].astype(str).str.contains(
                "journals.plos.org"
            ).all(),
            "Specialty records cite the PLOS ONE study",
        )

    if "doi" in specialties.columns:
        check(
            specialties["doi"].astype(str).str.contains(
                "10.1371/journal.pone.0265951"
            ).all(),
            "Specialty records contain the correct DOI",
        )

    if "observation_granularity" in specialties.columns:
        check(
            specialties["observation_granularity"].astype(str)
            .str.contains("annual", case=False).all(),
            "Specialty observations are labelled as annual estimates",
        )

    if "reported_share_of_total_demand_percent" in specialties.columns:
        total_share = pd.to_numeric(
            specialties["reported_share_of_total_demand_percent"],
            errors="coerce",
        ).sum()

        # Allow a small rounding tolerance.
        check(
            abs(total_share - 100) <= 1,
            f"Specialty shares total approximately 100% "
            f"(actual: {total_share:.2f}%)",
        )

# 4. Validate study-summary data.
if summary is not None:
    check(len(summary) >= 5, "Study summary contains at least 5 metrics")

    if "metric" in summary.columns:
        check(summary["metric"].notna().all(),
              "Summary metric names are not missing")
        check(summary["metric"].is_unique,
              "Summary metric names are unique")

    if "value" in summary.columns:
        check_numeric(summary, "value", "Study summary")

    for column in ("unit", "status", "source_url", "doi"):
        if column in summary.columns:
            check(summary[column].notna().all(),
                  f"Study summary: {column} has no missing values")

    if "source_url" in summary.columns:
        check(
            summary["source_url"].astype(str).str.contains(
                "journals.plos.org"
            ).all(),
            "Summary records cite the PLOS ONE study",
        )

    if "doi" in summary.columns:
        check(
            summary["doi"].astype(str).str.contains(
                "10.1371/journal.pone.0265951"
            ).all(),
            "Summary records contain the correct DOI",
        )

# 5. Report.
print("\n" + "=" * 60)
print(f"RESULT: {passed} checks passed; {len(errors)} failed")
print("=" * 60)

print("\nData interpretation:")
print("- These are curated values transcribed from published research.")
print("- They are annual national estimates and study-level statistics.")
print("- They are not raw facility-level daily observations.")
print("- They cannot independently validate daily forecasts or transfers.")

if errors:
    print("\nFix the following issues:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print("\nAll real-world reference-data validation checks passed.")