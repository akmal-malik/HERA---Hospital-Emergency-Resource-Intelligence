
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# ---------------------------------------------------------
# HERA: Published Real-World Blood Research Analysis
# Run from the HERA project root:
# python python/analysis/real_world_research_analysis.py
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "real_world"
OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "real_world"
REPORT_PATH = PROJECT_ROOT / "docs" / "real_world_research_analysis.md"

COMPONENT_FILE = DATA_DIR / "india_blood_demand_supply_by_component.csv"
SPECIALTY_FILE = DATA_DIR / "india_blood_demand_by_specialty.csv"
SUMMARY_FILE = DATA_DIR / "india_blood_study_summary.csv"

SOURCE_URL = (
    "https://journals.plos.org/plosone/article"
    "?id=10.1371/journal.pone.0265951"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_data():
    """Load the three curated research datasets."""
    for path in (COMPONENT_FILE, SPECIALTY_FILE, SUMMARY_FILE):
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}\n"
                "Check that the CSV files are inside data/real_world/."
            )

    components = pd.read_csv(COMPONENT_FILE)
    specialties = pd.read_csv(SPECIALTY_FILE)
    summary = pd.read_csv(SUMMARY_FILE)

    return components, specialties, summary


def create_component_demand_chart(components):
    """Plot reported annual demand by blood component."""
    data = components.sort_values(
        "reported_national_demand_million_units"
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        data["component"],
        data["reported_national_demand_million_units"],
    )

    ax.bar_label(bars, fmt="%.2f", padding=4)
    ax.set_title("Reported National Annual Demand by Blood Component")
    ax.set_xlabel("Reported demand (million units per year)")
    ax.set_ylabel("Blood component")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)

    fig.text(
        0.01,
        0.01,
        "Source: Mammen et al. (2022). Values are published estimates.",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    path = OUTPUT_DIR / "component_annual_demand.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved chart: {path.relative_to(PROJECT_ROOT)}")


def create_supply_utilization_chart(components):
    """Compare reported supply-to-demand and utilization percentages."""
    data = components.copy().sort_values(
        "reported_supply_as_percent_of_demand"
    )

    positions = list(range(len(data)))
    height = 0.36

    fig, ax = plt.subplots(figsize=(11, 6.5))

    supply_bars = ax.barh(
        [p - height / 2 for p in positions],
        data["reported_supply_as_percent_of_demand"],
        height=height,
        label="Supply as % of demand",
    )

    utilization_bars = ax.barh(
        [p + height / 2 for p in positions],
        data["reported_utilization_as_percent_of_supply"],
        height=height,
        label="Utilization as % of supply",
    )

    ax.set_yticks(positions)
    ax.set_yticklabels(data["component"])
    ax.set_xlim(0, 115)
    ax.set_xlabel("Percentage (%)")
    ax.set_ylabel("Blood component")
    ax.set_title("Reported Supply and Utilization by Blood Component")
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)

    ax.bar_label(supply_bars, fmt="%.1f%%", padding=3, fontsize=8)
    ax.bar_label(utilization_bars, fmt="%.1f%%", padding=3, fontsize=8)

    fig.text(
        0.01,
        0.01,
        "Supply % uses demand as denominator; utilization % uses supply.",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    path = OUTPUT_DIR / "component_supply_utilization.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved chart: {path.relative_to(PROJECT_ROOT)}")


def create_specialty_demand_chart(specialties):
    """Plot reported annual demand by medical specialty."""
    data = specialties.sort_values(
        "reported_national_demand_million_units"
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        data["specialty"],
        data["reported_national_demand_million_units"],
    )

    labels = [
        f"{d:.1f} million ({s:.1f}%)"
        for d, s in zip(
            data["reported_national_demand_million_units"],
            data["reported_share_of_total_demand_percent"],
        )
    ]
    ax.bar_label(bars, labels=labels, padding=4, fontsize=9)

    ax.set_title("Reported National Annual Blood Demand by Specialty")
    ax.set_xlabel("Reported demand (million units per year)")
    ax.set_ylabel("Medical specialty")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)

    fig.text(
        0.01,
        0.01,
        "Demand values and shares are rounded values reported in the study.",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    path = OUTPUT_DIR / "specialty_annual_demand.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved chart: {path.relative_to(PROJECT_ROOT)}")


def build_report(components, specialties, summary):
    """Create a Markdown report from the loaded research data."""
    components = components.copy()
    specialties = specialties.copy()

    # This is a derived estimate, not a directly reported unit count.
    components["estimated_demand_supply_gap_percent"] = (
        100 - components["reported_supply_as_percent_of_demand"]
    )
    components["approx_unmet_demand_million_units"] = (
        components["reported_national_demand_million_units"]
        * components["estimated_demand_supply_gap_percent"]
        / 100
    )

    highest_demand = components.loc[
        components["reported_national_demand_million_units"].idxmax()
    ]
    lowest_supply = components.loc[
        components["reported_supply_as_percent_of_demand"].idxmin()
    ]
    highest_utilization = components.loc[
        components["reported_utilization_as_percent_of_supply"].idxmax()
    ]
    highest_specialty = specialties.loc[
        specialties["reported_national_demand_million_units"].idxmax()
    ]

    component_table = components[
        [
            "component",
            "reported_national_demand_million_units",
            "reported_supply_as_percent_of_demand",
            "estimated_demand_supply_gap_percent",
            "reported_utilization_as_percent_of_supply",
            "approx_unmet_demand_million_units",
        ]
    ].to_markdown(index=False, floatfmt=".2f")

    specialty_table = specialties[
        [
            "specialty",
            "reported_national_demand_million_units",
            "reported_share_of_total_demand_percent",
        ]
    ].to_markdown(index=False, floatfmt=".1f")

    summary_table = summary[
        ["metric", "value", "unit", "status"]
    ].to_markdown(index=False)

    report = f"""# HERA — Real-World Research Data Analysis

## 1. Objective

Explore published Indian blood-demand and supply estimates as external
research context for HERA's Blood Bank Intelligence module.

## 2. Source

Mammen JJ et al. (2022), *The clinical demand and supply of blood in India:
A National level estimation study*, PLOS ONE.

Source: {SOURCE_URL}

The CSV files are curated transcriptions of selected published findings.
They are not the study's raw facility-level dataset.

## 3. Blood-component demand and supply

{component_table}

### Observations

- **Largest reported component demand:** {highest_demand['component']}
  at {highest_demand['reported_national_demand_million_units']:.2f}
  million units annually.
- **Lowest reported supply-to-demand ratio:** {lowest_supply['component']}
  at {lowest_supply['reported_supply_as_percent_of_demand']:.1f}%.
- **Highest reported utilization of supply:** {highest_utilization['component']}
  at {highest_utilization['reported_utilization_as_percent_of_supply']:.1f}%.
- The supply gap percentage is calculated as 100% minus the reported
  supply-to-demand percentage.
- The approximate unmet-demand figures in the table are derived by applying
  that gap percentage to the reported demand. They are calculations based on
  rounded national estimates, not directly reported unit counts.

### Interpretation

A lower supply-to-demand percentage indicates a larger reported gap between
estimated demand and supply. High utilization percentages indicate that a
large share of reported supply was utilized. These national estimates do not
show how shortages vary by individual hospital, day, or blood group.

## 4. Demand by medical specialty

{specialty_table}

### Observation

The largest reported specialty category is **{highest_specialty['specialty']}**,
at {highest_specialty['reported_national_demand_million_units']:.1f}
million units ({highest_specialty['reported_share_of_total_demand_percent']:.1f}%
of the reported demand).

The demand values and percentages are rounded figures reported in the article.
They should not be treated as exact, patient-level observations.

## 5. Study-level statistics

{summary_table}

## 6. Charts generated

- `dashboard/real_world/component_annual_demand.png`
- `dashboard/real_world/component_supply_utilization.png`
- `dashboard/real_world/specialty_annual_demand.png`

## 7. Implications for HERA

This research provides external context for blood-demand and supply patterns
in India. It can inform problem framing, descriptive analysis and the
documentation of real-world relevance.

It does **not** provide the daily hospital-by-blood-group time series,
unit-level expiry records or inter-hospital transfer history needed to
directly evaluate HERA's daily forecasting and redistribution algorithms.

HERA's synthetic data must remain labelled as synthetic. The published
aggregate estimates must remain labelled as research-derived reference data.
The two datasets must not be merged as though they share the same granularity.

## 8. Limitations

1. The curated CSVs contain selected values transcribed from the article.
2. Values include rounded estimates and national extrapolations.
3. The study covers sampled facilities and national estimates; these are
   different levels of evidence and should not be conflated.
4. Aggregate annual values cannot establish daily or hospital-specific
   demand patterns.
5. This analysis is descriptive and does not establish causality or validate
   clinical inventory thresholds.
6. Figures should be checked against the original article before formal
   publication or high-stakes use.

## 9. Conclusion

The curated research data passed the implemented structural and range checks.
The analysis highlights differences in reported component demand, supply
coverage, utilization and specialty demand. It provides real-world context
for HERA, but additional granular operational data is needed to validate
forecasting and redistribution performance.

**Data status:** Research-derived aggregate reference data; not raw daily
hospital records.
"""

    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Saved report: {REPORT_PATH.relative_to(PROJECT_ROOT)}")


def main():
    print("=" * 65)
    print("HERA — REAL-WORLD RESEARCH DATA ANALYSIS")
    print("=" * 65)

    components, specialties, summary = load_data()

    print("\nLoaded datasets:")
    print(f"- Components: {len(components)} rows")
    print(f"- Specialties: {len(specialties)} rows")
    print(f"- Study summary: {len(summary)} rows")

    print("\nComponent demand, supply and utilization:")
    print(
        components[
            [
                "component",
                "reported_national_demand_million_units",
                "reported_supply_as_percent_of_demand",
                "reported_utilization_as_percent_of_supply",
            ]
        ].to_string(index=False)
    )

    print("\nSpecialty demand:")
    print(
        specialties[
            [
                "specialty",
                "reported_national_demand_million_units",
                "reported_share_of_total_demand_percent",
            ]
        ].to_string(index=False)
    )

    create_component_demand_chart(components)
    create_supply_utilization_chart(components)
    create_specialty_demand_chart(specialties)
    build_report(components, specialties, summary)

    print("\n" + "=" * 65)
    print("REAL-WORLD RESEARCH ANALYSIS COMPLETE")
    print("=" * 65)
    print(f"Charts folder: {OUTPUT_DIR.relative_to(PROJECT_ROOT)}")
    print(f"Report: {REPORT_PATH.relative_to(PROJECT_ROOT)}")
    print("\nRemember: aggregate research data cannot validate daily forecasts.")


if __name__ == "__main__":
    main()
