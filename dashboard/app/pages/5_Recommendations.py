
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from utils.data_loader import load_blood_history

from theme import apply_hera_theme

st.set_page_config(
    page_title="HERA | Recommendations",
    page_icon="🔄",
    layout="wide",
)

apply_hera_theme()


st.title("Recommendations & Redistribution")
st.caption(
    "Identify potential surplus and shortage locations "
    "using historical inventory and demand."
)

st.info(
    "Research simulation using synthetic data. Recommendations are "
    "candidate transfers only—not real transfer orders or clinical "
    "decisions. Unit-level eligibility, compatibility, transport, "
    "and expiry checks are not implemented here."
)

# ---------------------------------------------------------
# Load data
# ---------------------------------------------------------

df = load_blood_history()

if df.empty:
    st.error("Blood-bank history could not be loaded.")
    st.stop()

required = {
    "date",
    "hospital_id",
    "blood_group",
    "closing_stock",
    "rolling_7_day_demand",
}

missing = sorted(required - set(df.columns))

if missing:
    st.error(f"Missing required columns: {', '.join(missing)}")
    st.stop()

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["closing_stock"] = pd.to_numeric(
    df["closing_stock"], errors="coerce"
)
df["rolling_7_day_demand"] = pd.to_numeric(
    df["rolling_7_day_demand"], errors="coerce"
)

df = df.dropna(
    subset=["date", "hospital_id", "blood_group", "closing_stock"]
).copy()

if df.empty:
    st.error("No valid inventory records were found.")
    st.stop()

# Use the latest available date in the dataset.
latest_date = df["date"].max()
snapshot = df[df["date"] == latest_date].copy()

# Aggregate safely in case duplicate rows exist for a key.
snapshot = (
    snapshot.groupby(
        ["hospital_id", "blood_group"],
        as_index=False,
    )
    .agg(
        closing_stock=("closing_stock", "sum"),
        daily_demand=("rolling_7_day_demand", "mean"),
    )
)

snapshot["daily_demand"] = snapshot["daily_demand"].clip(lower=0)

st.caption(
    f"Snapshot date: {latest_date:%d %B %Y} · "
    "Coverage uses the dataset's trailing 7-day average demand."
)

# ---------------------------------------------------------
# Recommendation settings
# ---------------------------------------------------------

st.sidebar.header("Recommendation Settings")

donor_coverage_days = st.sidebar.slider(
    "Donor must retain at least (days of demand)",
    min_value=3,
    max_value=30,
    value=7,
    step=1,
)

recipient_target_days = st.sidebar.slider(
    "Recipient target stock (days of demand)",
    min_value=1,
    max_value=7,
    value=3,
    step=1,
)

minimum_transfer = st.sidebar.number_input(
    "Minimum candidate transfer (units)",
    min_value=1,
    max_value=100,
    value=1,
    step=1,
)

if recipient_target_days >= donor_coverage_days:
    st.sidebar.warning(
        "The recipient target should be lower than the donor's "
        "retained coverage threshold."
    )
    st.stop()

# ---------------------------------------------------------
# Calculate candidate surplus and deficits
# ---------------------------------------------------------

snapshot["stock_coverage_days"] = np.where(
    snapshot["daily_demand"] > 0,
    snapshot["closing_stock"] / snapshot["daily_demand"],
    np.nan,
)

snapshot["donor_retention_stock"] = (
    snapshot["daily_demand"] * donor_coverage_days
)

snapshot["recipient_target_stock"] = (
    snapshot["daily_demand"] * recipient_target_days
)

snapshot["candidate_surplus"] = np.floor(
    (
        snapshot["closing_stock"]
        - snapshot["donor_retention_stock"]
    ).clip(lower=0)
)

snapshot["candidate_deficit"] = np.ceil(
    (
        snapshot["recipient_target_stock"]
        - snapshot["closing_stock"]
    ).clip(lower=0)
)

# Avoid recommending transfers when demand history is missing,
# non-positive, or the inventory record is negative.
valid_demand = snapshot["daily_demand"].notna() & (
    snapshot["daily_demand"] > 0
)

snapshot.loc[~valid_demand, "candidate_surplus"] = 0
snapshot.loc[~valid_demand, "candidate_deficit"] = 0

donors = snapshot[snapshot["candidate_surplus"] > 0].copy()
recipients = snapshot[snapshot["candidate_deficit"] > 0].copy()

# ---------------------------------------------------------
# Match donor and recipient for the same blood group.
# Greedy allocation is a heuristic, not a global optimizer.
# ---------------------------------------------------------

recommendations = []

for blood_group in sorted(snapshot["blood_group"].unique()):
    group_donors = donors[
        donors["blood_group"] == blood_group
    ].sort_values("candidate_surplus", ascending=False).copy()

    group_recipients = recipients[
        recipients["blood_group"] == blood_group
    ].sort_values("candidate_deficit", ascending=False).copy()

    donor_remaining = {
        idx: int(row["candidate_surplus"])
        for idx, row in group_donors.iterrows()
    }

    recipient_remaining = {
        idx: int(row["candidate_deficit"])
        for idx, row in group_recipients.iterrows()
    }

    for donor_idx, donor in group_donors.iterrows():
        for recipient_idx, recipient in group_recipients.iterrows():
            if donor["hospital_id"] == recipient["hospital_id"]:
                continue

            available = donor_remaining[donor_idx]
            needed = recipient_remaining[recipient_idx]

            transfer_units = min(available, needed)

            if transfer_units < minimum_transfer:
                continue

            donor_remaining[donor_idx] -= transfer_units
            recipient_remaining[recipient_idx] -= transfer_units

            donor_post_stock = (
                donor["closing_stock"] - transfer_units
            )
            recipient_post_stock = (
                recipient["closing_stock"] + transfer_units
            )

            donor_coverage_after = (
                donor_post_stock / donor["daily_demand"]
                if donor["daily_demand"] > 0
                else np.nan
            )

            recipient_coverage_after = (
                recipient_post_stock / recipient["daily_demand"]
                if recipient["daily_demand"] > 0
                else np.nan
            )

            recommendations.append({
                "blood_group": blood_group,
                "from_hospital": donor["hospital_id"],
                "to_hospital": recipient["hospital_id"],
                "candidate_units": int(transfer_units),
                "donor_stock_before": donor["closing_stock"],
                "donor_stock_after": donor_post_stock,
                "recipient_stock_before": recipient["closing_stock"],
                "recipient_stock_after": recipient_post_stock,
                "donor_coverage_before_days": donor["stock_coverage_days"],
                "donor_coverage_after_days": donor_coverage_after,
                "recipient_coverage_before_days": recipient["stock_coverage_days"],
                "recipient_coverage_after_days": recipient_coverage_after,
                "status": "Candidate — requires verification",
            })

            if donor_remaining[donor_idx] <= 0:
                break

recommendations_df = pd.DataFrame(recommendations)

# ---------------------------------------------------------
# Summary
# ---------------------------------------------------------

st.subheader("Redistribution Overview")

candidate_count = len(recommendations_df)
candidate_units = (
    int(recommendations_df["candidate_units"].sum())
    if candidate_count
    else 0
)

low_coverage_count = int(
    (
        snapshot["stock_coverage_days"].notna()
        & (
            snapshot["stock_coverage_days"]
            < recipient_target_days
        )
    ).sum()
)

c1, c2, c3 = st.columns(3)
c1.metric("Candidate transfers", f"{candidate_count:,}")
c2.metric("Candidate units", f"{candidate_units:,}")
c3.metric("Low-coverage records", f"{low_coverage_count:,}")

st.caption(
    "These counts describe candidate recommendations and "
    "hospital–blood-group records, not confirmed transfers or "
    "distinct hospitals."
)

st.divider()

# ---------------------------------------------------------
# Coverage overview
# ---------------------------------------------------------

st.subheader("Stock Coverage by Hospital and Blood Group")

coverage_chart = snapshot.copy()
coverage_chart["coverage_display"] = coverage_chart[
    "stock_coverage_days"
].clip(upper=60)

fig = px.bar(
    coverage_chart,
    x="hospital_id",
    y="coverage_display",
    color="blood_group",
    barmode="group",
    hover_data=[
        "closing_stock",
        "daily_demand",
        "stock_coverage_days",
    ],
    title="Estimated Days of Demand Covered",
    labels={
        "hospital_id": "Hospital",
        "coverage_display": "Coverage days (chart capped at 60)",
        "blood_group": "Blood group",
        "closing_stock": "Recorded stock",
        "daily_demand": "Average daily demand",
        "stock_coverage_days": "Calculated coverage days",
    },
)
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Coverage = recorded closing stock ÷ trailing 7-day average demand. "
    "Where average demand is zero, coverage is undefined."
)

st.divider()

# ---------------------------------------------------------
# Candidate recommendations
# ---------------------------------------------------------

st.subheader("Candidate Transfer Recommendations")

if recommendations_df.empty:
    st.success(
        "No candidate transfers meet the current settings. "
        "This does not guarantee that every hospital has sufficient stock."
    )
else:
    display = recommendations_df.copy()

    numeric_columns = [
        "donor_coverage_before_days",
        "donor_coverage_after_days",
        "recipient_coverage_before_days",
        "recipient_coverage_after_days",
    ]

    display[numeric_columns] = display[numeric_columns].round(2)

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
    )

    csv_data = recommendations_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download candidate recommendations",
        data=csv_data,
        file_name="hera_candidate_redistribution.csv",
        mime="text/csv",
    )

st.warning(
    "Before any real transfer, verify individual unit IDs, expiry, "
    "blood component and compatibility requirements, storage conditions, "
    "transport time, local policy, and authorization. This page performs "
    "none of those clinical or logistical checks."
)

# ---------------------------------------------------------
# Explain the heuristic
# ---------------------------------------------------------

with st.expander("How are these recommendations calculated?"):
    st.markdown(
        f"""
        **Donor rule**

        A hospital is considered a candidate donor only when its
        recorded stock exceeds **{donor_coverage_days} days** of its
        trailing average daily demand. The excess is the candidate
        surplus.

        **Recipient rule**

        A hospital is considered a candidate recipient when its
        stock is below **{recipient_target_days} days** of its
        trailing average daily demand. The difference is its
        candidate deficit.

        **Matching rule**

        The demonstration matches candidate donors and recipients
        with the same recorded blood group, up to the smaller of
        the donor's remaining surplus and recipient's remaining deficit.

        This is a greedy heuristic. It does not optimize transport cost,
        clinical compatibility, unit expiry, or global network outcomes.
        """
    )

st.caption(
    "HERA ◆ | Candidate redistribution simulation | Synthetic data"
)
