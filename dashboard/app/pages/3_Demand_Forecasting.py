
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from utils.data_loader import (
    load_rolling_predictions,
    load_monthly_forecast_metrics,
)

from theme import apply_hera_theme

st.set_page_config(
    page_title="HERA | Demand Forecasting",
    page_icon="📈",
    layout="wide",
)
apply_hera_theme()

st.title("Demand Forecasting")
st.caption(
    "Historical demand predictions, model evaluation, "
    "and forecast error analysis."
)

st.info(
    "These are historical validation predictions from synthetic "
    "2025 data, not live forecasts for current hospital demand."
)

# ---------------------------------------------------------
# Load data
# ---------------------------------------------------------

df = load_rolling_predictions()
monthly = load_monthly_forecast_metrics()

if df.empty:
    st.error("Rolling-validation predictions could not be loaded.")
    st.stop()

required = {
    "date",
    "hospital_id",
    "blood_group",
    "units_requested",
    "naive",
    "moving_average_7d",
    "exponential_smoothing",
    "random_forest",
    "xgboost",
    "validation_month",
}

missing = sorted(required - set(df.columns))

if missing:
    st.error(f"Missing prediction columns: {', '.join(missing)}")
    st.stop()

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date", "units_requested"]).copy()

MODELS = {
    "Naive baseline": "naive",
    "7-day moving average": "moving_average_7d",
    "Exponential smoothing": "exponential_smoothing",
    "Random Forest": "random_forest",
    "XGBoost": "xgboost",
}

# ---------------------------------------------------------
# Filters
# ---------------------------------------------------------

st.sidebar.header("Forecast Filters")

hospitals = sorted(df["hospital_id"].dropna().unique())
groups = sorted(df["blood_group"].dropna().unique())
months = sorted(df["validation_month"].dropna().unique())

selected_hospitals = st.sidebar.multiselect(
    "Hospitals",
    hospitals,
    default=hospitals,
)

selected_groups = st.sidebar.multiselect(
    "Blood groups",
    groups,
    default=groups,
)

selected_months = st.sidebar.multiselect(
    "Validation months",
    months,
    default=months,
)

selected_model_label = st.sidebar.selectbox(
    "Forecast model",
    list(MODELS.keys()),
    index=list(MODELS.keys()).index("Random Forest"),
)

model_column = MODELS[selected_model_label]

filtered = df[
    df["hospital_id"].isin(selected_hospitals)
    & df["blood_group"].isin(selected_groups)
    & df["validation_month"].isin(selected_months)
].copy()

if filtered.empty:
    st.warning("No prediction records match the selected filters.")
    st.stop()

filtered[model_column] = pd.to_numeric(
    filtered[model_column], errors="coerce"
)

filtered = filtered.dropna(
    subset=["units_requested", model_column]
)

if filtered.empty:
    st.warning("There are no valid predictions for these filters.")
    st.stop()

# ---------------------------------------------------------
# Calculate metrics for current selection
# ---------------------------------------------------------

actual = filtered["units_requested"].to_numpy(dtype=float)
predicted = filtered[model_column].to_numpy(dtype=float)

errors = predicted - actual
absolute_errors = np.abs(errors)
total_actual = np.abs(actual).sum()

mae = absolute_errors.mean()
rmse = np.sqrt(np.mean(errors ** 2))
wape = (
    absolute_errors.sum() / total_actual * 100
    if total_actual > 0
    else np.nan
)
underforecast_rate = (errors < 0).mean() * 100
mean_bias = errors.mean()

# ---------------------------------------------------------
# Summary metrics
# ---------------------------------------------------------

st.subheader("Forecast Performance")

st.write(
    f"Selected model: **{selected_model_label}** · "
    f"{len(filtered):,} matched observations"
)

c1, c2, c3 = st.columns(3)
c1.metric("Mean absolute error (MAE)", f"{mae:.3f}")
c2.metric("Root mean squared error", f"{rmse:.3f}")
c3.metric(
    "Weighted absolute percentage error",
    f"{wape:.2f}%" if not np.isnan(wape) else "N/A",
)

c4, c5 = st.columns(2)
c4.metric("Underforecast rate", f"{underforecast_rate:.2f}%")
c5.metric("Mean bias", f"{mean_bias:+.3f} units")

with st.expander("How to interpret these metrics"):
    st.markdown(
        """
        - **MAE:** Average absolute difference between the prediction
          and actual demand, measured in units.
        - **RMSE:** Penalizes large forecast errors more heavily.
        - **WAPE:** Total absolute error divided by total actual demand.
        - **Underforecast rate:** Percentage of observations where
          predicted demand was below actual demand.
        - **Mean bias:** Prediction minus actual demand. Positive means
          average overforecasting; negative means average underforecasting.

        A lower error is generally better, but underforecasting can be
        especially important when blood availability is limited.
        """
    )

st.divider()

# ---------------------------------------------------------
# Actual vs predicted demand
# ---------------------------------------------------------

st.subheader("Actual vs Predicted Demand")

daily = (
    filtered.groupby("date", as_index=False)
    .agg(
        actual_demand=("units_requested", "sum"),
        predicted_demand=(model_column, "sum"),
    )
)

daily_long = daily.melt(
    id_vars="date",
    value_vars=["actual_demand", "predicted_demand"],
    var_name="series",
    value_name="units",
)

daily_long["series"] = daily_long["series"].map({
    "actual_demand": "Actual demand",
    "predicted_demand": "Predicted demand",
})

fig = px.line(
    daily_long,
    x="date",
    y="units",
    color="series",
    markers=False,
    title=f"Actual vs Predicted Demand — {selected_model_label}",
    labels={
        "date": "Date",
        "units": "Units",
        "series": "Series",
    },
)
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Values are aggregated across the selected hospitals and blood "
    "groups. These are one-step-ahead historical validation predictions."
)

# ---------------------------------------------------------
# Compare models on the exact same filtered records
# ---------------------------------------------------------

st.divider()
st.subheader("Compare All Models")

comparison_rows = []

for label, column in MODELS.items():
    valid = filtered.dropna(subset=[column])

    if valid.empty:
        continue

    y = valid["units_requested"].to_numpy(dtype=float)
    p = valid[column].to_numpy(dtype=float)
    e = p - y

    comparison_rows.append({
        "Model": label,
        "Observations": len(valid),
        "MAE": np.abs(e).mean(),
        "RMSE": np.sqrt(np.mean(e ** 2)),
        "WAPE (%)": (
            np.abs(e).sum() / np.abs(y).sum() * 100
            if np.abs(y).sum() > 0
            else np.nan
        ),
        "Underforecast rate (%)": (e < 0).mean() * 100,
    })

comparison = pd.DataFrame(comparison_rows).sort_values("MAE")

left, right = st.columns(2)

with left:
    fig = px.bar(
        comparison,
        x="Model",
        y="MAE",
        title="Model Comparison — MAE",
        labels={"Model": "Model", "MAE": "Mean absolute error"},
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        comparison,
        x="Model",
        y="Underforecast rate (%)",
        title="Model Comparison — Underforecasting",
        labels={"Model": "Model", "Underforecast rate (%)": "Rate (%)"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    comparison.round(4),
    use_container_width=True,
    hide_index=True,
)

# ---------------------------------------------------------
# Monthly performance
# ---------------------------------------------------------

st.divider()
st.subheader("Month-by-Month Performance")

if not monthly.empty:
    required_monthly = {
        "validation_month", "model", "mae", "rmse", "wape_pct"
    }

    if required_monthly.issubset(monthly.columns):
        monthly_copy = monthly.copy()

        monthly_copy["validation_month"] = (
            monthly_copy["validation_month"].astype(str)
        )

        available = monthly_copy[
            monthly_copy["model"] == model_column
        ].sort_values("validation_month")

        if not available.empty:
            fig = px.line(
                available,
                x="validation_month",
                y="mae",
                markers=True,
                title=f"Monthly MAE — {selected_model_label}",
                labels={
                    "validation_month": "Validation month",
                    "mae": "MAE",
                },
            )
            st.plotly_chart(fig, use_container_width=True)

        st.caption(
            "The monthly comparison file contains metrics for the full "
            "hospital and blood-group population. Use the filtered "
            "comparison above for your current selection."
        )
    else:
        st.warning("The monthly metrics file has an unexpected schema.")

# ---------------------------------------------------------
# Forecast error analysis
# ---------------------------------------------------------

st.divider()
st.subheader("Where Are Forecast Errors Highest?")

error_data = filtered.copy()
error_data["absolute_error"] = np.abs(
    error_data[model_column] - error_data["units_requested"]
)
error_data["signed_error"] = (
    error_data[model_column] - error_data["units_requested"]
)

group_error = (
    error_data.groupby("blood_group", as_index=False)
    .agg(
        observations=("absolute_error", "size"),
        mae=("absolute_error", "mean"),
        mean_bias=("signed_error", "mean"),
    )
    .sort_values("mae", ascending=False)
)

fig = px.bar(
    group_error,
    x="blood_group",
    y="mae",
    title="Forecast MAE by Blood Group",
    labels={"blood_group": "Blood group", "mae": "MAE"},
)
st.plotly_chart(fig, use_container_width=True)

hospital_error = (
    error_data.groupby("hospital_id", as_index=False)
    .agg(
        observations=("absolute_error", "size"),
        mae=("absolute_error", "mean"),
        mean_bias=("signed_error", "mean"),
    )
    .sort_values("mae", ascending=False)
)

st.markdown("**Forecast errors by hospital**")
st.dataframe(
    hospital_error.round(4),
    use_container_width=True,
    hide_index=True,
)

# ---------------------------------------------------------
# Inspect prediction records
# ---------------------------------------------------------

with st.expander("Inspect individual predictions"):
    detail = filtered.copy()
    detail["forecast_error"] = (
        detail[model_column] - detail["units_requested"]
    )
    detail["absolute_error"] = detail["forecast_error"].abs()

    st.dataframe(
        detail.sort_values("absolute_error", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

st.caption(
    "HERA ◆ | Historical forecasting evaluation | Synthetic dataset"
)
