
import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_loader import (
    load_blood_history,
    load_rolling_predictions,
    load_monthly_forecast_metrics,
    load_overall_forecast_metrics,
    load_operational_risk,
    load_operational_summary,
    load_high_risk_cases,
    source_status,
)

from theme import apply_hera_theme

st.set_page_config(
    page_title="HERA | Data & Experiments",
    page_icon="📊",
    layout="wide",
)

apply_hera_theme()

st.title("Data & Experiments")
st.caption(
    "Dataset documentation, forecasting validation, and "
    "operational-risk experiment results."
)

st.info(
    "The current history dataset is synthetic. These results evaluate "
    "models on that dataset and should not be interpreted as validated "
    "clinical performance."
)

# ---------------------------------------------------------
# Source availability
# ---------------------------------------------------------

st.header("1. Data Source Status")

status = source_status()

if isinstance(status, pd.DataFrame):
    st.dataframe(status, use_container_width=True, hide_index=True)
else:
    st.write(status)

# ---------------------------------------------------------
# Dataset profile
# ---------------------------------------------------------

st.header("2. Dataset Profile")

history = load_blood_history()

if history.empty:
    st.warning("Blood history could not be loaded.")
else:
    history["date"] = pd.to_datetime(
        history["date"], errors="coerce"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Records", f"{len(history):,}")

    if "hospital_id" in history.columns:
        c2.metric(
            "Hospitals",
            f"{history['hospital_id'].nunique():,}",
        )

    if "blood_group" in history.columns:
        c3.metric(
            "Blood groups",
            f"{history['blood_group'].nunique():,}",
        )

    valid_dates = history["date"].dropna()

    if not valid_dates.empty:
        c4.metric(
            "Date range",
            f"{valid_dates.min():%d %b %Y} – "
            f"{valid_dates.max():%d %b %Y}",
        )

    st.markdown("**Available columns**")
    st.code(", ".join(history.columns.astype(str)), language=None)

    if "date" in history.columns:
        daily_records = (
            history.dropna(subset=["date"])
            .groupby(history["date"].dt.to_period("M"))
            .size()
            .rename("records")
            .reset_index()
        )

        daily_records["month"] = (
            daily_records["date"].astype(str)
        )

        fig = px.bar(
            daily_records,
            x="month",
            y="records",
            title="Records per Month",
            labels={
                "month": "Month",
                "records": "Records",
            },
        )
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("Preview dataset"):
        st.dataframe(
            history.head(100),
            use_container_width=True,
            hide_index=True,
        )

    st.download_button(
        "Download processed history CSV",
        data=history.to_csv(index=False).encode("utf-8"),
        file_name="hera_processed_blood_history.csv",
        mime="text/csv",
    )

# ---------------------------------------------------------
# Forecasting validation
# ---------------------------------------------------------

st.divider()
st.header("3. Forecasting Model Comparison")

overall = load_overall_forecast_metrics()
monthly = load_monthly_forecast_metrics()
predictions = load_rolling_predictions()

if overall.empty:
    st.warning(
        "Overall model comparison results are unavailable. "
        "Check the rolling-validation output files."
    )
else:
    st.markdown(
        "The overall comparison summarizes the available rolling "
        "validation predictions. Lower MAE and RMSE generally indicate "
        "smaller prediction errors."
    )

    st.dataframe(
        overall,
        use_container_width=True,
        hide_index=True,
    )

    mae_column = next(
        (
            col for col in overall.columns
            if col.lower() == "mae"
        ),
        None,
    )

    model_column = next(
        (
            col for col in overall.columns
            if col.lower() in ["model", "model_name"]
        ),
        None,
    )

    if mae_column and model_column:
        chart_data = overall.copy()
        chart_data[mae_column] = pd.to_numeric(
            chart_data[mae_column], errors="coerce"
        )
        chart_data = chart_data.dropna(subset=[mae_column])

        fig = px.bar(
            chart_data.sort_values(mae_column),
            x=model_column,
            y=mae_column,
            title="Overall MAE by Model — Lower Is Better",
            labels={
                model_column: "Model",
                mae_column: "MAE",
            },
        )
        st.plotly_chart(fig, use_container_width=True)

if not monthly.empty:
    st.subheader("Monthly Validation Results")
    st.dataframe(
        monthly,
        use_container_width=True,
        hide_index=True,
    )

    month_column = next(
        (
            col for col in monthly.columns
            if col.lower() in ["month", "validation_month"]
        ),
        None,
    )

    monthly_mae_column = next(
        (
            col for col in monthly.columns
            if col.lower() == "mae"
        ),
        None,
    )

    monthly_model_column = next(
        (
            col for col in monthly.columns
            if col.lower() in ["model", "model_name"]
        ),
        None,
    )

    if month_column and monthly_mae_column and monthly_model_column:
        chart_data = monthly.copy()
        chart_data[monthly_mae_column] = pd.to_numeric(
            chart_data[monthly_mae_column], errors="coerce"
        )
        chart_data = chart_data.dropna(
            subset=[monthly_mae_column]
        )

        fig = px.line(
            chart_data,
            x=month_column,
            y=monthly_mae_column,
            color=monthly_model_column,
            markers=True,
            title="Monthly MAE by Model",
            labels={
                month_column: "Validation month",
                monthly_mae_column: "MAE",
                monthly_model_column: "Model",
            },
        )
        st.plotly_chart(fig, use_container_width=True)

if not predictions.empty:
    with st.expander("Inspect rolling validation predictions"):
        st.dataframe(
            predictions.head(500),
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            "Download rolling predictions CSV",
            data=predictions.to_csv(index=False).encode("utf-8"),
            file_name="hera_rolling_predictions.csv",
            mime="text/csv",
        )

# ---------------------------------------------------------
# Operational risk experiment
# ---------------------------------------------------------

st.divider()
st.header("4. Operational-Risk Analysis")

risk_summary = load_operational_summary()
risk_details = load_operational_risk()
high_risk = load_high_risk_cases()

if not risk_summary.empty:
    st.subheader("Forecast Performance Summary")
    st.dataframe(
        risk_summary,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.warning("Operational-risk summary is unavailable.")

if not risk_details.empty:
    st.subheader("Forecast Errors by Risk Category")
    st.dataframe(
        risk_details,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.warning("Operational-risk breakdown is unavailable.")

if not high_risk.empty:
    st.subheader("Underforecast Cases with Unfulfilled Demand")
    st.caption(
        "These are historical evaluation records flagged by the existing "
        "analysis—not live alerts or proof that forecasting caused a shortage."
    )

    st.dataframe(
        high_risk.head(500),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download flagged cases CSV",
        data=high_risk.to_csv(index=False).encode("utf-8"),
        file_name="hera_underforecast_risk_cases.csv",
        mime="text/csv",
    )
else:
    st.write(
        "No flagged cases were loaded, or the corresponding file is empty."
    )

# ---------------------------------------------------------
# Interpretation and limitations
# ---------------------------------------------------------

st.divider()
st.header("5. How to Interpret These Experiments")

st.markdown(
    """
    - **MAE:** average absolute difference between actual and predicted demand.
    - **RMSE:** gives larger errors more influence than MAE.
    - **WAPE:** total absolute error divided by total actual demand,
      expressed as a percentage.
    - **Underforecasting:** predicted demand is below actual demand.
    - **Rolling validation:** evaluates predictions across successive
      time periods rather than relying on a single month.
    - **Operational-risk analysis:** checks whether forecast errors differ
      across records marked by shortage or inventory-risk conditions.
    """
)

st.warning(
    "Important limitations: the dataset is synthetic; historical model "
    "performance is not a clinical validation; aggregate stock is not "
    "unit-level inventory; and association between forecast errors and "
    "shortage records does not establish causation. Further testing with "
    "representative, appropriately governed real-world data is needed."
)

st.caption("HERA ◆ | Data & Experiments")
