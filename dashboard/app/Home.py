
import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_loader import (
    load_blood_history,
    load_overall_forecast_metrics,
    load_operational_risk,
)

from theme import apply_hera_theme

st.set_page_config(
    page_title="HERA | Blood Bank Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_hera_theme()

# ---------------------------------------------------------
# Header
# ---------------------------------------------------------

st.title("◆ HERA")
st.caption("Hospital Emergency & Resource Intelligence Platform")

st.markdown(
    """
    **Blood Bank Intelligence System**

    A research prototype for exploring blood inventory, forecasting demand,
    identifying operational risks, and evaluating redistribution strategies.
    """
)

st.info(
    "Research prototype · Synthetic 2025 data · "
    "Not connected to live hospital inventory"
)

# ---------------------------------------------------------
# Load data
# ---------------------------------------------------------

history = load_blood_history()
forecast_metrics = load_overall_forecast_metrics()
risk_data = load_operational_risk()

if history.empty:
    st.error(
        "The historical dataset could not be loaded. "
        "Check the configured data path."
    )
    st.stop()

history["date"] = pd.to_datetime(history["date"], errors="coerce")
history = history.dropna(subset=["date"])

if history.empty:
    st.error("No valid dates were found in the historical dataset.")
    st.stop()

latest_date = history["date"].max()
latest_records = history[history["date"] == latest_date]

# ---------------------------------------------------------
# High-level metrics
# ---------------------------------------------------------

total_hospitals = history["hospital_id"].nunique()
total_blood_groups = history["blood_group"].nunique()
total_records = len(history)
latest_stock = latest_records["closing_stock"].sum()

st.subheader("System Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Hospitals in dataset", f"{total_hospitals:,}")
c2.metric("Blood groups tracked", f"{total_blood_groups:,}")
c3.metric("Historical records", f"{total_records:,}")
c4.metric("Recorded closing stock", f"{latest_stock:,.0f}")

st.caption(
    f"Latest available inventory snapshot: {latest_date:%d %B %Y}. "
    "Stock is historical recorded stock, not live availability."
)

# ---------------------------------------------------------
# Overview charts
# ---------------------------------------------------------

st.divider()
st.subheader("Demand & Inventory Trends")

daily = (
    history.groupby("date", as_index=False)
    .agg(
        requested=("units_requested", "sum"),
        transfused=("units_transfused", "sum"),
        closing_stock=("closing_stock", "sum"),
    )
    .sort_values("date")
)

left, right = st.columns(2)

with left:
    fig = px.line(
        daily,
        x="date",
        y=["requested", "transfused"],
        title="Daily Demand vs Transfused Units",
        labels={
            "date": "Date",
            "value": "Units",
            "variable": "Measure",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.line(
        daily,
        x="date",
        y="closing_stock",
        title="Recorded Closing Stock",
        labels={
            "date": "Date",
            "closing_stock": "Units",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------
# Forecasting summary
# ---------------------------------------------------------

st.divider()
st.subheader("Forecasting Snapshot")

if not forecast_metrics.empty:
    metrics = forecast_metrics.copy()

    if {"model", "mae"}.issubset(metrics.columns):
        metrics["mae"] = pd.to_numeric(
            metrics["mae"], errors="coerce"
        )
        metrics = metrics.dropna(subset=["mae"]).sort_values("mae")

        if not metrics.empty:
            best = metrics.iloc[0]

            a, b = st.columns(2)
            a.metric("Lowest pooled MAE", f"{best['mae']:.3f}")
            b.metric("Model", str(best["model"]))

            fig = px.bar(
                metrics,
                x="model",
                y="mae",
                title="Pooled Forecasting Error — Lower Is Better",
                labels={"model": "Model", "mae": "MAE"},
            )
            st.plotly_chart(fig, use_container_width=True)

            st.caption(
                "Summary of saved rolling-validation results. "
                "This is retrospective evaluation, not a live forecast."
            )
        else:
            st.warning("No valid MAE values are available.")
    else:
        st.warning(
            "Forecast metrics do not contain the expected model and MAE columns."
        )
else:
    st.warning("Forecasting metrics are unavailable.")

# ---------------------------------------------------------
# Operational risk snapshot
# ---------------------------------------------------------

st.divider()
st.subheader("Operational Risk Snapshot")

if not risk_data.empty and {
    "model",
    "condition",
    "condition_present",
    "n",
}.issubset(risk_data.columns):

    rf_risk = risk_data[
        risk_data["model"] == "random_forest"
    ].copy()

    if not rf_risk.empty:
        display_columns = [
            column
            for column in [
                "condition",
                "condition_present",
                "n",
                "mae",
                "underforecast_rate_pct",
            ]
            if column in rf_risk.columns
        ]

        st.dataframe(
            rf_risk[display_columns],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.write(
            "No Random Forest risk breakdown is available in the saved results."
        )
else:
    st.write("Operational-risk results are unavailable.")

st.caption(
    "Risk associations in synthetic records do not establish causation "
    "or demonstrate improved patient outcomes."
)

# ---------------------------------------------------------
# Module navigation
# ---------------------------------------------------------

st.divider()
st.subheader("Explore HERA")

st.write(
    "Open a module to explore the underlying inventory data, "
    "forecasting experiments, or simulated recommendations."
)

col1, col2 = st.columns(2)

with col1:
    st.page_link(
        "pages/1_Blood_Inventory.py",
        label="Blood Inventory Management",
        icon="🩸",
        help="Explore historical stock and inventory movements.",
    )

    st.page_link(
        "pages/2_CPP_Engine_FEFO.py",
        label="C++ Engine & FEFO",
        icon="⚙️",
        help="Explore the separate FEFO demonstration.",
    )

    st.page_link(
        "pages/3_Demand_Forecasting.py",
        label="Demand Forecasting",
        icon="📈",
        help="Compare historical forecasting models.",
    )

with col2:
    st.page_link(
        "pages/4_Shortage_Expiry_Risk.py",
        label="Shortage & Expiry Risk",
        icon="⚠️",
        help="Explore historical operational-risk indicators.",
    )

    st.page_link(
        "pages/5_Recommendations.py",
        label="Recommendations & Redistribution",
        icon="🔄",
        help="Explore candidate redistribution recommendations.",
    )

    st.page_link(
        "pages/6_Data_Experiments.py",
        label="Data & Experiments",
        icon="🧪",
        help="Review datasets, validation results, and experiments.",
    )

st.divider()

st.caption(
    "HERA ◆ | Research prototype | Synthetic historical data"
)
