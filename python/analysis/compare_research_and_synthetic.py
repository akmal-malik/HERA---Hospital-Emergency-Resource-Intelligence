
from pathlib import Path

import pandas as pd


# =========================================================
# HERA: Research vs Synthetic Data Comparison
# Run from the HERA project root:
# python python/analysis/compare_research_and_synthetic.py
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_FILE = (
    PROJECT_ROOT / "data" / "synthetic" / "blood_bank_history_2025.csv"
)
COMPONENT_FILE = (
    PROJECT_ROOT / "data" / "real_world"
    / "india_blood_demand_supply_by_component.csv"
)
SPECIALTY_FILE = (
    PROJECT_ROOT / "data" / "real_world"
    / "india_blood_demand_by_specialty.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "real_world"
DOCS_DIR = PROJECT_ROOT / "docs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

REPORT_FILE = DOCS_DIR / "research_vs_synthetic_comparison.md"


def load_data():
    """Load synthetic operational data and published research data."""
    required_files = [
        SYNTHETIC_FILE,
        COMPONENT_FILE,
        SPECIALTY_FILE,
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}\n"
                "Check the project paths before running the analysis."
            )

    synthetic = pd.read_csv(SYNTHETIC_FILE, parse_dates=["date"])
    components = pd.read_csv(COMPONENT_FILE)
    specialties = pd.read_csv(SPECIALTY_FILE)

    return synthetic, components, specialties


def validate_synthetic_data(df):
    """Perform basic checks before summarizing the synthetic dataset."""
    required_columns = [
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

    missing = sorted(set(required_columns) - set(df.columns))
    if missing:
        raise ValueError(f"Synthetic dataset is missing columns: {missing}")

    if df.empty:
        raise ValueError("Synthetic dataset is empty.")

    if df[required_columns].isnull().any().any():
        raise ValueError(
            "Missing values found in required columns. "
            "Investigate before proceeding."
        )

    if (df["units_requested"] < 0).any():
        raise ValueError("Negative requested-unit values detected.")

    if (df["units_transfused"] < 0).any():
        raise ValueError("Negative transfused-unit values detected.")

    if (df["unfulfilled_demand"] < 0).any():
        raise ValueError("Negative unfulfilled-demand values detected.")

    duplicate_keys = df.duplicated(
        subset=["date", "hospital_id", "blood_group"]
    ).sum()

    if duplicate_keys:
        raise ValueError(
            f"Found {duplicate_keys} duplicate date/hospital/blood-group rows."
        )

    print("PASS: Required synthetic columns are present.")
    print("PASS: Required fields contain no missing values.")
    print("PASS: Demand values are non-negative.")
    print("PASS: Date/hospital/blood-group keys are unique.")


def safe_rate(numerator, denominator):
    """Return a percentage, or None when the denominator is zero."""
    if denominator == 0:
        return None
    return numerator / denominator * 100


def make_synthetic_summary(df):
    """Summarize the synthetic operational dataset."""
    requested = int(df["units_requested"].sum())
    transfused = int(df["units_transfused"].sum())
    unfulfilled = int(df["unfulfilled_demand"].sum())
    expired = int(df["units_expired"].sum())
    emergency = int(df["emergency_requests"].sum())
    transferred_in = int(df["units_transferred_in"].sum())
    transferred_out = int(df["units_transferred_out"].sum())

    summary = pd.DataFrame(
        [
            ("Records", len(df), "rows"),
            ("Unique hospitals", df["hospital_id"].nunique(), "hospitals"),
            ("Unique blood groups", df["blood_group"].nunique(), "groups"),
            ("Unique dates", df["date"].nunique(), "days"),
            ("First date", df["date"].min().date().isoformat(), "date"),
            ("Last date", df["date"].max().date().isoformat(), "date"),
            ("Total requested", requested, "units"),
            ("Total transfused", transfused, "units"),
            ("Total unfulfilled demand", unfulfilled, "units"),
            ("Total expired", expired, "units"),
            ("Total emergency requests", emergency, "requests"),
            ("Total transferred in", transferred_in, "units"),
            ("Total transferred out", transferred_out, "units"),
            (
                "Transfused / requested",
                round(safe_rate(transfused, requested), 2)
                if requested else None,
                "%",
            ),
            (
                "Unfulfilled / requested",
                round(safe_rate(unfulfilled, requested), 2)
                if requested else None,
                "%",
            ),
            (
                "Expired / transfused",
                round(safe_rate(expired, transfused), 2)
                if transfused else None,
                "%",
            ),
        ],
        columns=["metric", "value", "unit"],
    )

    return summary


def make_group_summary(df, group_column):
    """Create a summary grouped by blood group or hospital."""
    grouped = (
        df.groupby(group_column, as_index=False)
        .agg(
            records=("date", "size"),
            requested=("units_requested", "sum"),
            transfused=("units_transfused", "sum"),
            unfulfilled=("unfulfilled_demand", "sum"),
            expired=("units_expired", "sum"),
            emergency_requests=("emergency_requests", "sum"),
            transferred_in=("units_transferred_in", "sum"),
            transferred_out=("units_transferred_out", "sum"),
        )
    )

    grouped["unfulfilled_rate_percent"] = (
        grouped["unfulfilled"]
        / grouped["requested"].replace(0, pd.NA)
        * 100
    ).round(2)

    grouped["fulfillment_rate_percent"] = (
        grouped["transfused"]
        / grouped["requested"].replace(0, pd.NA)
        * 100
    ).round(2)

    return grouped


def markdown_table(df):
    """Render a DataFrame as Markdown without extra dependencies."""
    display = df.copy()

    for column in display.columns:
        display[column] = display[column].map(
            lambda value: (
                ""
                if pd.isna(value)
                else str(value).replace("|", r"\|").replace("\n", " ")
            )
        )

    headers = [str(column) for column in display.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]

    for row in display.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(row) + " |")

    return "\n".join(lines)


def build_report(
    synthetic,
    components,
    specialties,
    summary,
    by_group,
    by_hospital,
):
    """Write the comparison report with explicit limitations."""
    highest_group = by_group.sort_values(
        "requested", ascending=False
    ).iloc[0]

    highest_shortage_group = by_group.sort_values(
        "unfulfilled", ascending=False
    ).iloc[0]

    highest_shortage_hospital = by_hospital.sort_values(
        "unfulfilled", ascending=False
    ).iloc[0]

    highest_research_demand = components.loc[
        components["reported_national_demand_million_units"].idxmax()
    ]

    lowest_research_supply = components.loc[
        components["reported_supply_as_percent_of_demand"].idxmin()
    ]

    largest_specialty = specialties.loc[
        specialties["reported_share_of_total_demand_percent"].idxmax()
    ]

    total_requested = int(synthetic["units_requested"].sum())
    total_unfulfilled = int(synthetic["unfulfilled_demand"].sum())

    consistency_difference = int(
        (
            synthetic["units_requested"]
            - synthetic["units_transfused"]
            - synthetic["unfulfilled_demand"]
        ).sum()
    )

    report = f"""# HERA — Research vs Synthetic Data Comparison

## 1. Purpose

This report compares two different types of evidence used in HERA:

- A synthetic daily operational dataset created for the HERA prototype.
- Curated aggregate figures from published research on blood demand and
  supply in India.

The purpose is to assess what each source contributes. This is not a
statistical validation of the synthetic data against national observations.

## 2. Data sources and granularity

### Synthetic operational data

- File: `data/synthetic/blood_bank_history_2025.csv`
- Records: {len(synthetic):,}
- Dates: {synthetic["date"].min().date()} to {synthetic["date"].max().date()}
- Hospitals represented: {synthetic["hospital_id"].nunique()}
- Blood groups represented: {synthetic["blood_group"].nunique()}
- Granularity: daily hospital × blood-group records.
- Status: simulated data generated for HERA.

### Published research data

- Study: Mammen JJ et al. (2022), *The clinical demand and supply of blood
  in India: A National level estimation study*.
- Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0265951
- Curated files: component demand/supply and specialty demand CSVs.
- Granularity: published aggregate estimates and rounded percentages.
- Status: research-derived reference data, not raw facility-level daily data.

## 3. Synthetic operational summary

{markdown_table(summary)}

### Operational observations

- Total synthetic requests: {total_requested:,} units.
- Total synthetic unfulfilled demand: {total_unfulfilled:,} units.
- Blood group with the largest synthetic requested volume:
  {highest_group["blood_group"]} ({int(highest_group["requested"]):,} units).
- Blood group with the largest synthetic unfulfilled volume:
  {highest_shortage_group["blood_group"]}
  ({int(highest_shortage_group["unfulfilled"]):,} units).
- Hospital with the largest synthetic unfulfilled volume:
  hospital {highest_shortage_hospital["hospital_id"]}
  ({int(highest_shortage_hospital["unfulfilled"]):,} units).

These are properties of the simulation, not measured results from real hospitals.

### Request accounting check

The aggregate difference between requested units and the sum of transfused
and unfulfilled units is {consistency_difference:,}.

A zero result means the aggregate totals balance under this identity.
A non-zero result requires investigating the simulation's definitions and
accounting before relying on the rates.

## 4. Published research findings

### Blood components

{markdown_table(components[[
    "component",
    "reported_national_demand_million_units",
    "reported_supply_as_percent_of_demand",
    "reported_utilization_as_percent_of_supply",
]])}

- Highest reported annual component demand:
  {highest_research_demand["component"]} at
  {highest_research_demand["reported_national_demand_million_units"]:.2f}
  million units.
- Lowest reported supply-to-demand percentage:
  {lowest_research_supply["component"]} at
  {lowest_research_supply["reported_supply_as_percent_of_demand"]:.1f}%.

### Demand by specialty

{markdown_table(specialties[[
    "specialty",
    "reported_national_demand_million_units",
    "reported_share_of_total_demand_percent",
]])}

The largest reported specialty share is {largest_specialty["specialty"]},
at {largest_specialty["reported_share_of_total_demand_percent"]:.1f}%.

## 5. What can and cannot be compared?

| Topic | What we can say | What we cannot conclude |
|---|---|---|
| Demand | Both sources describe blood demand in different contexts. | Synthetic annual request totals do not validate national demand estimates. |
| Blood categories | Research includes blood components; simulation includes blood groups. | A blood group such as O+ is not the same category as a component such as platelets. |
| Supply | Research reports supply relative to demand. | Synthetic units received cannot establish real-world national supply coverage. |
| Utilization | The paper reports utilization as a percentage of supply. | Synthetic transfusions are not an independent measurement of real-world utilization. |
| Shortages | Synthetic unfulfilled requests can test prototype shortage logic. | Simulated shortages do not establish actual hospital shortage rates. |
| Expiry | Synthetic expiry values allow testing inventory and wastage analysis. | These values do not validate real-world expiry rates. |
| Forecasting | The simulation supports controlled forecasting experiments. | Annual aggregate research figures cannot evaluate daily forecast accuracy. |
| Redistribution | The simulation supports testing allocation constraints. | The paper's aggregate figures do not validate specific hospital-to-hospital transfers. |

## 6. Interpretation for HERA

The published study gives HERA real-world context for the importance of
blood demand, supply coverage and utilization. The synthetic dataset provides
the daily structure required to prototype forecasting and inventory
optimization workflows.

The two sources are complementary, but they are not interchangeable.
Research-derived estimates can help frame the problem; the simulation can
help test code and controlled scenarios. Neither, by itself, demonstrates
that HERA is clinically validated or ready for operational hospital use.

## 7. Data required for stronger validation

Future validation would benefit from de-identified operational data containing
daily dates, hospital identifiers, blood component and blood group, requests,
fulfilled and unfulfilled demand, inventory levels, expiry dates, and transfers.
The definitions and measurement periods would need to be documented and
consistent.

## 8. Conclusion

HERA now separates published aggregate research from simulated daily
operations and documents the limits of comparison. This is an important
data-governance and analytical step. Further validation requires granular,
reliable operational data rather than treating simulation outputs as real-world
evidence.
"""

    REPORT_FILE.write_text(report, encoding="utf-8")


def main():
    print("=" * 68)
    print("HERA — RESEARCH VS SYNTHETIC COMPARISON")
    print("=" * 68)

    synthetic, components, specialties = load_data()
    validate_synthetic_data(synthetic)

    summary = make_synthetic_summary(synthetic)
    by_group = make_group_summary(synthetic, "blood_group")
    by_hospital = make_group_summary(synthetic, "hospital_id")

    # Include hospital type for interpretation, while retaining hospital ID.
    hospital_types = (
        synthetic[["hospital_id", "hospital_type"]]
        .drop_duplicates()
    )
    by_hospital = by_hospital.merge(
        hospital_types, on="hospital_id", how="left"
    )

    summary_path = OUTPUT_DIR / "synthetic_operational_summary.csv"
    group_path = OUTPUT_DIR / "synthetic_by_blood_group.csv"
    hospital_path = OUTPUT_DIR / "synthetic_by_hospital.csv"

    summary.to_csv(summary_path, index=False)
    by_group.to_csv(group_path, index=False)
    by_hospital.to_csv(hospital_path, index=False)

    build_report(
        synthetic,
        components,
        specialties,
        summary,
        by_group,
        by_hospital,
    )

    print("\nSynthetic operational summary:")
    print(summary.to_string(index=False))

    print("\nSynthetic demand by blood group:")
    print(
        by_group[
            [
                "blood_group",
                "requested",
                "transfused",
                "unfulfilled",
                "unfulfilled_rate_percent",
            ]
        ].to_string(index=False)
    )

    print("\nSynthetic demand by hospital:")
    print(
        by_hospital[
            [
                "hospital_id",
                "hospital_type",
                "requested",
                "unfulfilled",
                "unfulfilled_rate_percent",
            ]
        ].to_string(index=False)
    )

    print("\nGenerated files:")
    print(f"- {summary_path.relative_to(PROJECT_ROOT)}")
    print(f"- {group_path.relative_to(PROJECT_ROOT)}")
    print(f"- {hospital_path.relative_to(PROJECT_ROOT)}")
    print(f"- {REPORT_FILE.relative_to(PROJECT_ROOT)}")

    print("\nImportant: synthetic results are not real-world measurements.")
    print("\nCOMPARISON ANALYSIS COMPLETE")


if __name__ == "__main__":
    main()
