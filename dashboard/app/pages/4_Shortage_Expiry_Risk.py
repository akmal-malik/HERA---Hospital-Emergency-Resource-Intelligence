
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from utils.data_loader import (
    load_blood_history,
    load_rolling_predictions,
)

from theme import apply_hera_theme

st.set_page_config(
    page_title="HERA | Shortage & Expiry Risk",
    page_icon="⚠️",
    layout="wide",
)

apply_hera_theme()

st.title("Shortage & Expiry Risk")
st.caption(
    "Identify historical shortages, zero-stock records, expiry, "
    "and demand-forecasting errors."
)

st.info(
    "This analysis uses synthetic historical records. These indicators "
    "are retrospective signals, not live alerts or clinical decisions."
)

# ---------------------------------------------------------
# Load sources
# ---------------------------------------------------------

history = load_blood_history()
predictions = load_rolling_predictions()

if history.empty:
    st.error("Blood-bank history could not be loaded.")
    st.stop()

required_history = {
    "date", "hospital_id", "blood_group",
    "units_requested", "unfulfilled_demand",
    "closing_stock", "units_expired",
}

missing = sorted(required_history - set(history.columns))

if missing:
    st.error(f"Missing inventory columns: {', '.join(missing)}")
    st.stop()

history["date"] = pd.to_datetime(history["date"], errors="coerce")
history = history.dropna(subset=["date"]).copy()

# ---------------------------------------------------------
# Filters
# ---------------------------------------------------------

st.sidebar.header("Risk Filters")

min_date = history["date"].min().date()
max_date = history["date"].max().date()

date_range = st.sidebar.date_input(
    "Historical date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

hospital_options = sorted(history["hospital_id"].dropna().unique())
group_options = sorted(history["blood_group"].dropna().unique())

selected_hospitals = st.sidebar.multiselect(
    "Hospitals",
    hospital_options,
    default=hospital_options,
)

selected_groups = st.sidebar.multiselect(
    "Blood groups",
    group_options,
    default=group_options,
)

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.warning("Select both a start date and an end date.")
    st.stop()

start_date, end_date = date_range

if start_date > end_date:
    st.warning("The start date must be before the end date.")
    st.stop()

data = history[
    history["date"].dt.date.between(start_date, end_date)
    & history["hospital_id"].isin(selected_hospitals)
    & history["blood_group"].isin(selected_groups)
].copy()

if data.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------------------------------------------------
# Risk flags
# ---------------------------------------------------------

data["unfulfilled_demand"] = data["unfulfilled_demand"].fillna(0)
data["closing_stock"] = data["closing_stock"].fillna(0)
data["units_expired"] = data["units_expired"].fillna(0)

data["has_unfulfilled_demand"] = data["unfulfilled_demand"] > 0
data["has_zero_closing_stock"] = data["closing_stock"] <= 0
data["has_expiry"] = data["units_expired"] > 0

data["has_inventory_risk"] = (
    data["has_unfulfilled_demand"]
    | data["has_zero_closing_stock"]
)

# ---------------------------------------------------------
# KPI cards
# ---------------------------------------------------------

total_unfulfilled = data["unfulfilled_demand"].sum()
zero_stock_records = int(data["has_zero_closing_stock"].sum())
unfulfilled_records = int(data["has_unfulfilled_demand"].sum())
expiry_records = int(data["has_expiry"].sum())
total_expired = data["units_expired"].sum()
risk_records = int(data["has_inventory_risk"].sum())

st.subheader("Risk Summary")

c1, c2, c3 = st.columns(3)
c1.metric("Unfulfilled units", f"{total_unfulfilled:,.0f}")
c2.metric("Zero-stock records", f"{zero_stock_records:,}")
c3.metric("Records with expiry", f"{expiry_records:,}")

c4, c5, c6 = st.columns(3)
c4.metric("Unfulfilled-demand records", f"{unfulfilled_records:,}")
c5.metric("Units expired", f"{total_expired:,.0f}")
c6.metric("Shortage/zero-stock records", f"{risk_records:,}")

st.caption(
    "Record counts refer to hospital–blood-group–date observations, "
    "not necessarily distinct calendar days."
)

st.divider()

# ---------------------------------------------------------
# Monthly trends
# ---------------------------------------------------------

st.subheader("Monthly Risk Trends")

data["month"] = data["date"].dt.to_period("M").astype(str)

monthly = (
    data.groupby("month", as_index=False)
    .agg(
        unfulfilled_units=("unfulfilled_demand", "sum"),
        expired_units=("units_expired", "sum"),
        zero_stock_records=("has_zero_closing_stock", "sum"),
        shortage_records=("has_unfulfilled_demand", "sum"),
    )
)

left, right = st.columns(2)

with left:
    fig = px.line(
        monthly,
        x="month",
        y=["unfulfilled_units", "expired_units"],
        markers=True,
        title="Unfulfilled Demand and Expired Units",
        labels={
            "month": "Month",
            "value": "Units",
            "variable": "Measure",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        monthly,
        x="month",
        y=["zero_stock_records", "shortage_records"],
        barmode="group",
        title="Monthly Risk Record Counts",
        labels={
            "month": "Month",
            "value": "Records",
            "variable": "Indicator",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------
# Hospital and blood-group risk rankings
# ---------------------------------------------------------

st.subheader("Highest-Risk Combinations")

ranking = (
    data.groupby(["hospital_id", "blood_group"], as_index=False)
    .agg(
        observations=("date", "size"),
        unfulfilled_units=("unfulfilled_demand", "sum"),
        expired_units=("units_expired", "sum"),
        zero_stock_records=("has_zero_closing_stock", "sum"),
        shortage_records=("has_unfulfilled_demand", "sum"),
    )
)

ranking["risk_score"] = (
    ranking["shortage_records"]
    + ranking["zero_stock_records"]
)

ranking = ranking.sort_values(
    ["risk_score", "unfulfilled_units", "expired_units"],
    ascending=False,
)

st.dataframe(
    ranking,
    use_container_width=True,
    hide_index=True,
)

fig = px.bar(
    ranking.head(15),
    x="hospital_id",
    y="unfulfilled_units",
    color="blood_group",
    hover_data=[
        "observations",
        "shortage_records",
        "zero_stock_records",
        "expired_units",
    ],
    title="Top 15 Hospital–Blood-Group Combinations by Unfulfilled Units",
    labels={
        "hospital_id": "Hospital",
        "unfulfilled_units": "Unfulfilled units",
        "blood_group": "Blood group",
    },
)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------
# Forecast errors on the validated period
# ---------------------------------------------------------

st.subheader("Forecasting Errors on Risk Records")

if predictions.empty:
    st.warning("Rolling predictions are unavailable.")
else:
    predictions["date"] = pd.to_datetime(
        predictions["date"], errors="coerce"
    )

    filtered_predictions = predictions[
        predictions["date"].dt.date.between(start_date, end_date)
        & predictions["hospital_id"].isin(selected_hospitals)
        & predictions["blood_group"].isin(selected_groups)
    ].copy()

    if filtered_predictions.empty:
        st.info(
            "Forecast predictions are available only for the rolling "
            "validation period, July–December 2025."
        )
    else:
        risk_keys = data[
            ["date", "hospital_id", "blood_group",
             "has_unfulfilled_demand", "has_zero_closing_stock"]
        ].copy()

        joined = filtered_predictions.merge(
            risk_keys,
            on=["date", "hospital_id", "blood_group"],
            how="left",
            validate="one_to_one",
        )

        joined["has_unfulfilled_demand"] = (
            joined["has_unfulfilled_demand"].fillna(False)
        )
        joined["has_zero_closing_stock"] = (
            joined["has_zero_closing_stock"].fillna(False)
        )

        joined["rf_absolute_error"] = (
            joined["random_forest"] - joined["units_requested"]
        ).abs()

        joined["rf_underforecast_gap"] = np.maximum(
            joined["units_requested"] - joined["random_forest"],
            0,
        )

        joined["risk_status"] = np.select(
            [
                joined["has_unfulfilled_demand"],
                joined["has_zero_closing_stock"],
            ],
            [
                "Unfulfilled demand",
                "Zero closing stock",
            ],
            default="Neither indicator",
        )

        risk_error = (
            joined.groupby("risk_status", as_index=False)
            .agg(
                observations=("date", "size"),
                mean_absolute_error=("rf_absolute_error", "mean"),
                mean_underforecast_gap=("rf_underforecast_gap", "mean"),
            )
        )

        st.dataframe(
            risk_error.round(3),
            use_container_width=True,
            hide_index=True,
        )

        st.caption(
            "These are associations in matched historical records. "
            "They do not show that forecast errors caused shortages."
        )

# ---------------------------------------------------------
# Detailed records
# ---------------------------------------------------------

st.divider()
st.subheader("Records Requiring Investigation")

attention = data[
    data["has_unfulfilled_demand"]
    | data["has_zero_closing_stock"]
    | data["has_expiry"]
].copy()

attention = attention.sort_values(
    ["unfulfilled_demand", "units_expired"],
    ascending=False,
)

st.dataframe(
    attention[
        [
            "date",
            "hospital_id",
            "blood_group",
            "units_requested",
            "unfulfilled_demand",
            "closing_stock",
            "units_expired",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)

csv = attention.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download filtered risk records",
    data=csv,
    file_name="hera_filtered_risk_records.csv",
    mime="text/csv",
)

st.caption(
    "HERA ◆ | Historical risk analysis | Synthetic data"
)
