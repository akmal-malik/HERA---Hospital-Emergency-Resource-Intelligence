
import sys
from pathlib import Path
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

# ---------------------------------------------------------
# Project setup
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / "config" / ".env")

from python.database.db_connection import get_test_db_connection
from theme import apply_hera_theme
from utils.data_loader import (
    load_blood_history,
    load_rolling_predictions,
    load_overall_forecast_metrics,
)

st.set_page_config(
    page_title="HERA | Blood Intelligence",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_hera_theme()

SAFE_DATABASE_NAME = "hera_test"
URGENT_DAYS = 3
SOON_DAYS = 7


# ---------------------------------------------------------
# Read-only database access
# ---------------------------------------------------------

@st.cache_data(ttl=30)
def load_live_inventory():
    """Read live unit-level inventory from the isolated test database."""
    connection = get_test_db_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT DATABASE() AS database_name")
        database_name = cursor.fetchone()["database_name"]

        if database_name != SAFE_DATABASE_NAME:
            raise RuntimeError(
                "Safety check failed: Blood Intelligence must use hera_test."
            )

        cursor.execute(
            """
            SELECT
                bu.unit_id,
                bu.hospital_id,
                h.hospital_name,
                bu.blood_group,
                bu.collection_date,
                bu.expiry_date,
                bu.status,
                CASE
                    WHEN bu.status = 'AVAILABLE'
                         AND bu.expiry_date >= CURRENT_DATE()
                    THEN 1
                    ELSE 0
                END AS allocation_eligible
            FROM blood_units bu
            LEFT JOIN hospitals h
                ON h.hospital_id = bu.hospital_id
            ORDER BY bu.expiry_date, bu.hospital_id, bu.blood_group
            """
        )

        records = cursor.fetchall()
        cursor.close()

        df = pd.DataFrame(records)

        if not df.empty:
            df["expiry_date"] = pd.to_datetime(
                df["expiry_date"], errors="coerce"
            )
            df["collection_date"] = pd.to_datetime(
                df["collection_date"], errors="coerce"
            )
            df["allocation_eligible"] = pd.to_numeric(
                df["allocation_eligible"], errors="coerce"
            ).fillna(0).astype(int)

        return df

    finally:
        connection.close()


# ---------------------------------------------------------
# Forecast and demand preparation
# ---------------------------------------------------------

@st.cache_data(ttl=60)
def load_historical_snapshot():
    """Build a planning snapshot from the existing synthetic history."""
    df = load_blood_history()

    required = {
        "date",
        "hospital_id",
        "blood_group",
        "units_requested",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            "Historical dataset is missing: "
            + ", ".join(sorted(missing))
        )

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["units_requested"] = pd.to_numeric(
        df["units_requested"], errors="coerce"
    )

    df["hospital_id"] = pd.to_numeric(
        df["hospital_id"], errors="coerce"
    )

    df = df.dropna(
        subset=["date", "hospital_id", "blood_group", "units_requested"]
    ).copy()

    df["hospital_id"] = df["hospital_id"].astype(int)
    df["units_requested"] = df["units_requested"].clip(lower=0)

    if df.empty:
        return pd.DataFrame(), None

    df = df.sort_values(
        ["hospital_id", "blood_group", "date"]
    )

    latest_date = df["date"].max()
    rows = []

    # Use the most recent seven observed demand records for each group.
    # This is a transparent planning estimate, not a live model prediction.
    for (hospital_id, blood_group), group in df.groupby(
        ["hospital_id", "blood_group"]
    ):
        recent = group.tail(7)

        if recent.empty:
            continue

        daily_demand = float(recent["units_requested"].mean())

        rows.append({
            "hospital_id": int(hospital_id),
            "blood_group": str(blood_group),
            "historical_daily_demand": daily_demand,
            "planning_demand_7d": daily_demand * 7,
            "safety_stock": daily_demand * 2,
            "emergency_buffer": daily_demand,
            "recommended_target_stock": daily_demand * 10,
            "history_through": latest_date,
            "demand_records_used": len(recent),
        })

    return pd.DataFrame(rows), latest_date


# ---------------------------------------------------------
# Page header
# ---------------------------------------------------------

st.title("💎 Blood Intelligence & Recommendations")
st.caption(
    "Forecast-informed inventory planning, stock risk, "
    "and expiry intelligence."
)

st.info(
    "Development prototype: demand estimates use the existing synthetic "
    "historical dataset. Current inventory comes from hera_test. "
    "Recommendations are planning aids, not clinical decisions or transfer "
    "orders. No inventory changes are made by this page."
)

# ---------------------------------------------------------
# Load sources
# ---------------------------------------------------------

try:
    inventory = load_live_inventory()
    planning, history_date = load_historical_snapshot()

except Exception as exc:
    st.error(f"Unable to load Blood Intelligence data: {exc}")
    st.stop()

if planning.empty:
    st.error(
        "No valid historical demand data was found. "
        "Check data/processed/blood_bank_history_2025_processed.csv."
    )
    st.stop()

today = pd.Timestamp(date.today()).normalize()

if inventory.empty:
    st.warning(
        "No blood units exist in hera_test. Planning estimates will still "
        "be shown, but all live-stock quantities will be zero."
    )
    stock_summary = pd.DataFrame(
        columns=[
            "hospital_id",
            "blood_group",
            "eligible_stock",
            "reserved_units",
            "expired_units",
            "expiring_3d",
            "expiring_7d",
            "total_recorded_units",
        ]
    )
else:
    inventory["days_to_expiry"] = (
        inventory["expiry_date"].dt.normalize() - today
    ).dt.days

    inventory["is_expired"] = (
        inventory["expiry_date"].notna()
        & (inventory["days_to_expiry"] < 0)
    )

    inventory["is_expiring_3d"] = (
        inventory["allocation_eligible"].eq(1)
        & inventory["days_to_expiry"].between(0, URGENT_DAYS)
    )

    inventory["is_expiring_7d"] = (
        inventory["allocation_eligible"].eq(1)
        & inventory["days_to_expiry"].between(0, SOON_DAYS)
    )

    stock_summary = (
        inventory.groupby(
            ["hospital_id", "blood_group"], as_index=False
        )
        .agg(
            eligible_stock=("allocation_eligible", "sum"),
            reserved_units=("status", lambda s: int(s.eq("RESERVED").sum())),
            expired_units=("is_expired", "sum"),
            expiring_3d=("is_expiring_3d", "sum"),
            expiring_7d=("is_expiring_7d", "sum"),
            total_recorded_units=("unit_id", "count"),
        )
    )

# ---------------------------------------------------------
# Combine planning demand with operational inventory
# ---------------------------------------------------------

intel = planning.merge(
    stock_summary,
    on=["hospital_id", "blood_group"],
    how="left",
)

count_columns = [
    "eligible_stock",
    "reserved_units",
    "expired_units",
    "expiring_3d",
    "expiring_7d",
    "total_recorded_units",
]

for column in count_columns:
    intel[column] = intel[column].fillna(0).astype(int)

intel["stock_gap"] = (
    intel["recommended_target_stock"] - intel["eligible_stock"]
)

intel["coverage_days"] = np.where(
    intel["historical_daily_demand"] > 0,
    intel["eligible_stock"] / intel["historical_daily_demand"],
    np.nan,
)

intel["replenishment_quantity"] = np.maximum(
    np.ceil(intel["stock_gap"]), 0
).astype(int)


def recommend_action(row):
    demand = row["historical_daily_demand"]
    stock = row["eligible_stock"]
    target = row["recommended_target_stock"]
    expiring = row["expiring_3d"]

    if expiring > 0 and stock <= target:
        return "EXPIRY REVIEW + STOCK RISK"

    if stock <= 0 and demand > 0:
        return "CRITICAL: NO ELIGIBLE STOCK"

    if demand > 0 and stock < target * 0.8:
        return "REPLENISH"

    if stock < target:
        return "REVIEW REPLENISHMENT"

    if stock > target * 1.5:
        return "POTENTIAL SURPLUS — REVIEW"

    if expiring > 0:
        return "EXPIRY REVIEW"

    return "HOLD / MONITOR"


intel["recommendation"] = intel.apply(recommend_action, axis=1)

intel["reason"] = intel.apply(
    lambda row: (
        f"{row['eligible_stock']} eligible units versus a "
        f"{row['recommended_target_stock']:.1f}-unit planning target; "
        f"estimated daily demand is "
        f"{row['historical_daily_demand']:.2f}."
    ),
    axis=1,
)

# ---------------------------------------------------------
# Filters
# ---------------------------------------------------------

st.sidebar.header("Intelligence Filters")

hospital_options = sorted(intel["hospital_id"].unique().tolist())
group_options = sorted(intel["blood_group"].unique().tolist())

selected_hospitals = st.sidebar.multiselect(
    "Hospitals",
    options=hospital_options,
    default=hospital_options,
)

selected_groups = st.sidebar.multiselect(
    "Blood groups",
    options=group_options,
    default=group_options,
)

filtered = intel[
    intel["hospital_id"].isin(selected_hospitals)
    & intel["blood_group"].isin(selected_groups)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------------------------------------------------
# KPI summary
# ---------------------------------------------------------

critical_count = int(
    filtered["recommendation"].eq("CRITICAL: NO ELIGIBLE STOCK").sum()
)

replenish_count = int(
    filtered["recommendation"].isin(
        ["REPLENISH", "REVIEW REPLENISHMENT"]
    ).sum()
)

near_expiry_count = int(filtered["expiring_3d"].sum())

total_eligible = int(filtered["eligible_stock"].sum())
total_reserved = int(filtered["reserved_units"].sum())

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Eligible units", f"{total_eligible:,}")
c2.metric("Reserved units", f"{total_reserved:,}")
c3.metric("Critical stockouts", f"{critical_count:,}")
c4.metric("Replenishment reviews", f"{replenish_count:,}")
c5.metric("Units expiring in 3 days", f"{near_expiry_count:,}")

st.caption(
    f"Demand history through {history_date:%d %b %Y}. "
    "Eligible stock includes only AVAILABLE units not yet expired. "
    "Reserved units are excluded from eligible stock."
)

st.divider()

# ---------------------------------------------------------
# Tabs
# ---------------------------------------------------------

tab_overview, tab_recommendations, tab_expiry, tab_validation, tab_data = st.tabs(
    [
        "Intelligence Overview",
        "Recommendations",
        "Expiry Risk",
        "Forecast Validation",
        "Detailed Data",
    ]
)


with tab_overview:
    st.subheader("Planning Target vs Eligible Inventory")

    chart_df = filtered.copy()

    chart_df["target_display"] = chart_df[
        "recommended_target_stock"
    ].round(1)

    fig = px.bar(
        chart_df,
        x="hospital_id",
        y="eligible_stock",
        color="blood_group",
        barmode="group",
        hover_data=[
            "recommended_target_stock",
            "historical_daily_demand",
            "coverage_days",
        ],
        title="Currently Eligible Units by Hospital and Blood Group",
        labels={
            "hospital_id": "Hospital ID",
            "eligible_stock": "Eligible units",
            "blood_group": "Blood group",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Stock Coverage")

    coverage = filtered.dropna(subset=["coverage_days"]).copy()

    if not coverage.empty:
        coverage["coverage_chart"] = coverage["coverage_days"].clip(upper=30)

        fig_coverage = px.bar(
            coverage,
            x="hospital_id",
            y="coverage_chart",
            color="blood_group",
            barmode="group",
            hover_data=["coverage_days", "eligible_stock"],
            title="Estimated Days of Demand Covered (chart capped at 30)",
            labels={
                "hospital_id": "Hospital ID",
                "coverage_chart": "Coverage days",
                "blood_group": "Blood group",
            },
        )
        st.plotly_chart(fig_coverage, use_container_width=True)
    else:
        st.info("Coverage is undefined because the estimated demand is zero.")

with tab_recommendations:
    st.subheader("Explainable Inventory Recommendations")

    # ---------------------------------------------------------
    # Test-only recommendation scenarios (no database writes)
    # ---------------------------------------------------------
    with st.expander("🧪 Test Recommendation Scenarios", expanded=True):
        st.caption(
            "Simulation only. These values are temporary and do not "
            "change MySQL inventory or the recommendations table."
        )

        test_source = filtered.iloc[0].copy()

        test_hospital = int(test_source["hospital_id"])
        test_group = str(test_source["blood_group"])
        test_target = float(test_source["recommended_target_stock"])

        st.write(
            f"Reference: Hospital {test_hospital} · {test_group} · "
            f"Planning target: {test_target:.2f} units"
        )

        scenario = st.selectbox(
            "Choose a scenario to simulate",
            [
                "Healthy stock — meet target",
                "Potential surplus — twice the target",
                "Low stock — half the target",
                "Critical stockout — zero units",
            ],
            key="recommendation_test_scenario",
        )

        if scenario == "Healthy stock — meet target":
            simulated_stock = test_target
        elif scenario == "Potential surplus — twice the target":
            simulated_stock = test_target * 2
        elif scenario == "Low stock — half the target":
            simulated_stock = test_target * 0.5
        else:
            simulated_stock = 0.0

        simulated_row = test_source.copy()
        simulated_row["eligible_stock"] = simulated_stock
        simulated_row["expiring_3d"] = 0

        simulated_row["recommendation"] = recommend_action(simulated_row)

        simulated_row["stock_gap"] = (
            test_target - simulated_stock
        )

        simulated_row["replenishment_quantity"] = int(
            np.ceil(max(simulated_row["stock_gap"], 0))
        )

        st.markdown("**Simulation result**")

        result1, result2, result3 = st.columns(3)

        result1.metric("Simulated eligible stock", f"{simulated_stock:.1f}")
        result2.metric("Target stock", f"{test_target:.1f}")
        result3.metric(
            "Stock gap",
            f"{simulated_row['stock_gap']:.1f}",
        )

        action = simulated_row["recommendation"]

        if action == "HOLD / MONITOR":
            st.success(f"Recommendation: {action}")
        elif action == "POTENTIAL SURPLUS — REVIEW":
            st.info(f"Recommendation: {action}")
        elif action == "REPLENISH":
            st.warning(f"Recommendation: {action}")
        else:
            st.error(f"Recommendation: {action}")

        st.write(
            f"**Expected outcome:** "
            f"{'HOLD / MONITOR' if scenario == 'Healthy stock — meet target' else 'POTENTIAL SURPLUS — REVIEW' if scenario == 'Potential surplus — twice the target' else 'REPLENISH' if scenario == 'Low stock — half the target' else 'CRITICAL: NO ELIGIBLE STOCK'}"
        )

        st.caption(
            "This tests the existing recommendation function with a copied "
            "row. No blood units are created, reserved, or deleted."
        )


    priority_order = {
        "CRITICAL: NO ELIGIBLE STOCK": 0,
        "EXPIRY REVIEW + STOCK RISK": 1,
        "REPLENISH": 2,
        "REVIEW REPLENISHMENT": 3,
        "EXPIRY REVIEW": 4,
        "POTENTIAL SURPLUS — REVIEW": 5,
        "HOLD / MONITOR": 6,
    }

    display = filtered.copy()
    display["priority"] = display["recommendation"].map(priority_order)
    display = display.sort_values(["priority", "stock_gap"], ascending=[True, False])

    display_columns = [
        "hospital_id",
        "blood_group",
        "historical_daily_demand",
        "planning_demand_7d",
        "safety_stock",
        "emergency_buffer",
        "recommended_target_stock",
        "eligible_stock",
        "reserved_units",
        "coverage_days",
        "stock_gap",
        "replenishment_quantity",
        "recommendation",
        "reason",
    ]

    st.dataframe(
        display[display_columns].round(2),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download filtered recommendations CSV",
        data=display[display_columns].to_csv(index=False).encode("utf-8"),
        file_name="hera_blood_intelligence_recommendations.csv",
        mime="text/csv",
    )

    st.caption(
        "Targets use a seven-day average-demand planning estimate, "
        "two days of safety stock, and one day of emergency buffer. "
        "Validate these policy parameters before operational use."
    )

with tab_expiry:
    st.subheader("Expiry and Inventory Risk")

    if inventory.empty:
        st.info("No unit-level inventory is available in hera_test.")
    else:
        expiry_view = inventory.copy()

        expiry_view["expiry_risk"] = np.select(
            [
                expiry_view["is_expired"],
                expiry_view["is_expiring_3d"],
                expiry_view["is_expiring_7d"],
            ],
            [
                "EXPIRED — INELIGIBLE",
                "URGENT — 0–3 DAYS",
                "SOON — 4–7 DAYS",
            ],
            default="NO IMMEDIATE EXPIRY ALERT",
        )

        expiry_view = expiry_view[
            expiry_view["is_expired"]
            | expiry_view["is_expiring_7d"]
        ].copy()

        if expiry_view.empty:
            st.success("No expired or near-expiry units were found.")
        else:
            st.dataframe(
                expiry_view[
                    [
                        "unit_id",
                        "hospital_id",
                        "hospital_name",
                        "blood_group",
                        "expiry_date",
                        "status",
                        "days_to_expiry",
                        "expiry_risk",
                    ]
                ].sort_values("expiry_date"),
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                "Download expiry-risk CSV",
                data=expiry_view.to_csv(index=False).encode("utf-8"),
                file_name="hera_expiry_risk.csv",
                mime="text/csv",
            )

    st.warning(
        "Expiry alerts are informational. Follow applicable blood-bank "
        "policy for quarantine, release, and disposition of units."
    )


with tab_validation:
    st.subheader("Historical Forecast Validation")
    st.caption(
        "Historical evaluation only: July–December 2025. "
        "These predictions are not forecasts for the current date."
    )

    try:
        predictions = load_rolling_predictions()
        metrics = load_overall_forecast_metrics()
    except Exception as exc:
        st.error(f"Could not load forecast validation data: {exc}")
        predictions = pd.DataFrame()
        metrics = pd.DataFrame()

    if predictions.empty:
        st.warning(
            "Saved predictions were not found. Check "
            "dashboard/rolling_monthly_validation/rolling_predictions.csv."
        )
    elif metrics.empty:
        st.warning(
            "Model metrics were not found. Check "
            "dashboard/rolling_monthly_validation/overall_model_comparison.csv."
        )
    else:
        predictions["date"] = pd.to_datetime(
            predictions["date"], errors="coerce"
        )

        for column in [
            "units_requested",
            "naive",
            "moving_average_7d",
            "exponential_smoothing",
            "random_forest",
            "xgboost",
        ]:
            if column in predictions.columns:
                predictions[column] = pd.to_numeric(
                    predictions[column], errors="coerce"
                )

        metrics["mae"] = pd.to_numeric(metrics["mae"], errors="coerce")
        metrics["rmse"] = pd.to_numeric(metrics["rmse"], errors="coerce")
        metrics["wape_pct"] = pd.to_numeric(
            metrics["wape_pct"], errors="coerce"
        )

        valid_metrics = metrics.dropna(subset=["mae", "rmse"])
        if not valid_metrics.empty:
            best = valid_metrics.sort_values("mae").iloc[0]

            m1, m2, m3 = st.columns(3)
            m1.metric("Lowest validation MAE", f"{best['mae']:.3f}")
            m2.metric("Corresponding RMSE", f"{best['rmse']:.3f}")
            m3.metric(
                "Corresponding WAPE",
                (
                    f"{best['wape_pct']:.2f}%"
                    if pd.notna(best.get("wape_pct"))
                    else "N/A"
                ),
            )

            st.success(
                f"Best model by pooled MAE in this evaluation: "
                f"{best['model']}"
            )

        st.markdown("#### Model comparison")

        metric_columns = [
            col for col in [
                "model",
                "n",
                "mae",
                "rmse",
                "wape_pct",
                "mean_signed_error",
                "underforecast_rate_pct",
            ]
            if col in metrics.columns
        ]

        st.dataframe(
            metrics[metric_columns].round(3),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Actual demand vs model predictions")

        available_hospitals = sorted(
            predictions["hospital_id"].dropna().unique().tolist()
        )
        available_groups = sorted(
            predictions["blood_group"].dropna().unique().tolist()
        )

        if available_hospitals and available_groups:
            default_hospital = (
                selected_hospitals[0]
                if selected_hospitals
                and selected_hospitals[0] in available_hospitals
                else available_hospitals[0]
            )

            default_group = (
                selected_groups[0]
                if selected_groups
                and selected_groups[0] in available_groups
                else available_groups[0]
            )

            f1, f2 = st.columns(2)

            with f1:
                validation_hospital = st.selectbox(
                    "Validation hospital",
                    available_hospitals,
                    index=available_hospitals.index(default_hospital),
                    key="validation_hospital",
                )

            with f2:
                validation_group = st.selectbox(
                    "Validation blood group",
                    available_groups,
                    index=available_groups.index(default_group),
                    key="validation_blood_group",
                )

            series = predictions[
                (predictions["hospital_id"] == validation_hospital)
                & (predictions["blood_group"] == validation_group)
            ].sort_values("date").copy()

            model_columns = [
                col for col in [
                    "naive",
                    "moving_average_7d",
                    "exponential_smoothing",
                    "random_forest",
                    "xgboost",
                ]
                if col in series.columns
            ]

            if not series.empty and model_columns:
                long_predictions = series.melt(
                    id_vars=["date", "units_requested"],
                    value_vars=model_columns,
                    var_name="series",
                    value_name="units",
                )

                actual = series[
                    ["date", "units_requested"]
                ].rename(columns={"units_requested": "units"})
                actual["series"] = "actual_demand"

                chart_data = pd.concat(
                    [actual, long_predictions],
                    ignore_index=True,
                )

                fig = px.line(
                    chart_data,
                    x="date",
                    y="units",
                    color="series",
                    title=(
                        f"Hospital {validation_hospital} · "
                        f"{validation_group} · 2025 validation period"
                    ),
                    labels={
                        "date": "Date",
                        "units": "Units requested",
                        "series": "Actual / model",
                    },
                )

                st.plotly_chart(fig, use_container_width=True)

                st.caption(
                    f"Showing {len(series):,} validation records for "
                    f"hospital {validation_hospital}, {validation_group}."
                )
            else:
                st.info("No predictions are available for this selection.")
        else:
            st.warning("Hospital or blood-group identifiers are unavailable.")


with tab_data:
    st.subheader("Source and Calculation Details")

    st.write("**Operational inventory source:** MySQL `hera_test.blood_units`")
    st.write(
        "**Historical demand source:** "
        "`data/processed/blood_bank_history_2025_processed.csv`"
    )
    st.write("**Historical data through:**", history_date.date())
    st.write("**Inventory records loaded:**", len(inventory))
    st.write("**Hospital–blood-group planning rows:**", len(intel))

    st.dataframe(
        filtered[
            [
                "hospital_id",
                "blood_group",
                "history_through",
                "demand_records_used",
                "historical_daily_demand",
                "eligible_stock",
                "reserved_units",
                "expired_units",
                "expiring_3d",
                "expiring_7d",
                "total_recorded_units",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        "This page currently calculates a transparent moving-average "
        "planning estimate from historical records. It does not read "
        "persisted forecasts or claim to run a trained model in real time."
    )

st.divider()
st.caption("HERA ◆ | Blood Intelligence | Read-only development prototype")
