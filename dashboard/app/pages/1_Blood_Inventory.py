"""HERA blood inventory dashboard: isolated test DB and C++ inventory CRUD.

Layout
------
Tab 1 | Live Inventory      – unit-level reads, metrics, manage (update/delete)
Tab 2 | Register Unit       – C++ CLI create form
Tab 3 | Historical Analytics– synthetic 2025 dataset, KPIs, charts
Tab 4 | Attention Required  – zero-stock / unfulfilled-demand snapshot
"""

from __future__ import annotations

import os
import subprocess
import sys
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------
# Project bootstrap
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.database.db_connection import get_test_db_connection  # noqa: E402
from theme import apply_hera_theme  # noqa: E402
from utils.data_loader import load_blood_history  # noqa: E402


# =====================================================================
# Configuration constants
# =====================================================================

CPP_CLI_PATH = (
    PROJECT_ROOT / "cpp" / "blood_bank" / "build" / "inventory_cli"
)
TEST_DB_NAME = "hera_test"
CLI_TIMEOUT_SECONDS = 20
FLASH_KEY = "inventory_flash"

HISTORY_REQUIRED_COLUMNS = [
    "date",
    "hospital_id",
    "blood_group",
    "opening_stock",
    "units_received",
    "units_requested",
    "units_transfused",
    "unfulfilled_demand",
    "units_expired",
    "closing_stock",
]

INVENTORY_DISPLAY_COLUMNS = [
    "unit_id",
    "hospital_name",
    "blood_group",
    "collection_date",
    "expiry_date",
    "status",
    "fridge_id",
    "shelf_id",
    "slot_number",
    "allocation_eligible",
]


# =====================================================================
# Page configuration
# =====================================================================

st.set_page_config(
    page_title="HERA | Blood Inventory",
    page_icon="🩸",
    layout="wide",
)
apply_hera_theme()


# =====================================================================
# Data access: isolated test database
# =====================================================================

@contextmanager
def test_db_connection():
    """Yield a live connection to the isolated ``hera_test`` database."""
    connection = get_test_db_connection()
    if connection is None:
        raise RuntimeError("Could not connect to the hera_test database.")
    try:
        yield connection
    finally:
        connection.close()


def load_test_inventory() -> pd.DataFrame:
    """Read unit-level inventory from the isolated ``hera_test`` database."""
    query = """
        SELECT
            bu.unit_id,
            h.hospital_name,
            bu.blood_group,
            bu.collection_date,
            bu.expiry_date,
            bu.status,
            bu.fridge_id,
            bu.shelf_id,
            bu.slot_number,
            CASE
                WHEN bu.status = 'AVAILABLE'
                 AND bu.expiry_date >= CURRENT_DATE()
                THEN 1
                ELSE 0
            END AS allocation_eligible
        FROM blood_units AS bu
        INNER JOIN hospitals AS h
            ON h.hospital_id = bu.hospital_id
        ORDER BY bu.expiry_date ASC, bu.unit_id ASC
    """
    with test_db_connection() as connection:
        return pd.read_sql_query(query, connection)


def fetch_test_active_hospitals() -> list[dict]:
    query = """
        SELECT hospital_id, hospital_code, hospital_name
        FROM hospitals
        WHERE is_active = 1
        ORDER BY hospital_name
    """
    with test_db_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(query)
            return cursor.fetchall()
        finally:
            cursor.close()


def fetch_test_blood_groups() -> list[dict]:
    query = """
        SELECT blood_group_id, blood_group
        FROM blood_groups
        ORDER BY blood_group_id
    """
    with test_db_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(query)
            return cursor.fetchall()
        finally:
            cursor.close()


# =====================================================================
# C++ inventory CLI bridge
# =====================================================================

def run_inventory_cli(*args: object) -> str:
    """Execute an inventory operation through the C++ CLI in ``hera_test``."""
    if not CPP_CLI_PATH.is_file():
        raise RuntimeError(
            "The C++ inventory CLI was not found. Build it with: "
            "cmake --build cpp/blood_bank/build --target inventory_cli"
        )

    env = os.environ.copy()
    env["HERA_DB_NAME"] = TEST_DB_NAME  # safety guard

    try:
        result = subprocess.run(
            [str(CPP_CLI_PATH), *(str(arg) for arg in args)],
            cwd=str(PROJECT_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("The C++ inventory operation timed out.") from exc
    except OSError as exc:
        raise RuntimeError(
            f"Unable to launch the C++ inventory CLI: {exc}"
        ) from exc

    if result.returncode != 0:
        details = "\n".join(
            part.strip()
            for part in (result.stderr, result.stdout)
            if part and part.strip()
        )
        raise RuntimeError(details or "The C++ inventory operation failed.")

    return result.stdout


def expect_cli_token(output: str, token: str) -> None:
    """Raise if the CLI output does not contain the expected token line."""
    if token not in output.splitlines():
        raise RuntimeError(
            f"C++ CLI did not confirm the operation (expected {token!r}). "
            f"Output: {output}"
        )


# =====================================================================
# UI utilities
# =====================================================================

def queue_flash(kind: str, message: str) -> None:
    """Queue a one-shot notification to display after the next rerun."""
    st.session_state[FLASH_KEY] = {"type": kind, "message": message}


def show_flash() -> None:
    """Display and clear any queued flash message."""
    flash = st.session_state.pop(FLASH_KEY, None)
    if not flash:
        return
    display = st.success if flash["type"] == "success" else st.error
    display(flash["message"])


def metric_row(metrics: list[tuple[str, str]]) -> None:
    """Render a horizontal strip of ``st.metric`` values."""
    columns = st.columns(len(metrics))
    for column, (label, value) in zip(columns, metrics):
        column.metric(label, value)


# =====================================================================
# Historical dataset preparation
# =====================================================================

def prepare_history_df(raw_df: pd.DataFrame | None) -> pd.DataFrame:
    """Validate and clean the synthetic blood-bank history dataset."""
    if raw_df is None or raw_df.empty:
        raise RuntimeError("Blood-bank history could not be loaded.")

    missing = [c for c in HISTORY_REQUIRED_COLUMNS if c not in raw_df.columns]
    if missing:
        raise RuntimeError(f"Missing required columns: {', '.join(missing)}")

    df = raw_df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    if df.empty:
        raise RuntimeError("No valid historical dates were found.")
    return df


# =====================================================================
# Sidebar — historical analytics filters
# =====================================================================

try:
    history_df = prepare_history_df(load_blood_history())
    history_error: Exception | None = None
except Exception as exc:  # noqa: BLE001 - surface any load failure
    history_df = None
    history_error = exc

st.sidebar.title("Filters")

if history_df is not None:
    min_date = history_df["date"].min().date()
    max_date = history_df["date"].max().date()

    date_range = st.sidebar.date_input(
        "Historical date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    hospital_choices = sorted(history_df["hospital_id"].dropna().unique())
    group_choices = sorted(history_df["blood_group"].dropna().unique())

    selected_hospitals = st.sidebar.multiselect(
        "Hospitals", options=hospital_choices, default=hospital_choices
    )
    selected_groups = st.sidebar.multiselect(
        "Blood groups", options=group_choices, default=group_choices
    )
else:
    date_range = None
    selected_hospitals = []
    selected_groups = []
    st.sidebar.info("Historical dataset unavailable.")


# =====================================================================
# Derive the filtered historical slice + snapshot once for reuse
# =====================================================================

filtered_df: pd.DataFrame | None = None
latest_snapshot: pd.DataFrame | None = None
latest_date: pd.Timestamp | None = None
analytics_problem: str | None = None

if history_df is not None:
    if (
        not isinstance(date_range, (tuple, list))
        or len(date_range) != 2
    ):
        analytics_problem = "Select both a start and an end date."
    else:
        start_date, end_date = date_range
        if start_date > end_date:
            analytics_problem = "The start date must be before the end date."
        else:
            filtered_df = history_df[
                history_df["date"].dt.date.between(start_date, end_date)
                & history_df["hospital_id"].isin(selected_hospitals)
                & history_df["blood_group"].isin(selected_groups)
            ].copy()

            if filtered_df.empty:
                analytics_problem = "No historical records match these filters."
            else:
                latest_date = filtered_df["date"].max()
                latest_snapshot = (
                    filtered_df[filtered_df["date"] == latest_date]
                    .sort_values("date")
                    .groupby(["hospital_id", "blood_group"], as_index=False)
                    .agg(
                        closing_stock=("closing_stock", "last"),
                        units_requested=("units_requested", "sum"),
                        unfulfilled_demand=("unfulfilled_demand", "sum"),
                        units_expired=("units_expired", "sum"),
                    )
                )


# =====================================================================
# Page header
# =====================================================================

st.title("Blood Inventory Management")
st.caption(
    "Inventory levels, blood-group availability, stock movements, "
    "and historical shortage indicators."
)
show_flash()

with st.expander("⚠️  Development mode notice", expanded=False):
    st.write(
        "Operational inventory reads and C++ inventory writes use the "
        "isolated **hera_test** database. The main HERA database is not "
        "modified by this page's inventory operations."
    )


# =====================================================================
# Tabs
# =====================================================================

tab_live, tab_register, tab_analytics, tab_attention = st.tabs(
    [
        "🩸  Live Inventory",
        "➕  Register Unit",
        "📊  Historical Analytics",
        "⚠️  Attention Required",
    ]
)


# ---------------------------------------------------------------------
# TAB 1 — Live inventory (test DB)
# ---------------------------------------------------------------------

with tab_live:
    st.subheader("Test Database Inventory")
    st.caption(
        "Unit-level records from `hera_test`. Eligibility indicates "
        "AVAILABLE status and a non-expired unit; it does not establish "
        "clinical compatibility."
    )

    try:
        inventory_df = load_test_inventory()

        if inventory_df.empty:
            st.info("No blood-unit records currently exist in hera_test.")
        else:
            inventory_df["expiry_date"] = pd.to_datetime(
                inventory_df["expiry_date"], errors="coerce"
            )

            total_units = len(inventory_df)
            available_units = int(inventory_df["status"].eq("AVAILABLE").sum())
            eligible_units = int(
                pd.to_numeric(
                    inventory_df["allocation_eligible"], errors="coerce"
                ).fillna(0).sum()
            )
            expired_units = int(
                (inventory_df["expiry_date"].dt.date < date.today()).sum()
            )
            transfused_units = int(
                inventory_df["status"].eq("TRANSFUSED").sum()
            )

            metric_row(
                [
                    ("Recorded units", f"{total_units:,}"),
                    ("Available status", f"{available_units:,}"),
                    ("Allocation eligible", f"{eligible_units:,}"),
                    ("Expired units", f"{expired_units:,}"),
                    ("Transfused units", f"{transfused_units:,}"),
                ]
            )

            st.caption(
                "Allocation eligibility is calculated from status and "
                "expiry date. It does not replace blood-group compatibility "
                "checks, crossmatching, clinical review, or authorization."
            )

            st.dataframe(
                inventory_df[INVENTORY_DISPLAY_COLUMNS],
                use_container_width=True,
                hide_index=True,
            )

            # ---------------------------------------------------------
            # Manage blood unit (update expiry / delete)
            # ---------------------------------------------------------
            st.divider()
            st.subheader("Manage Blood Unit")

            unit_options = inventory_df["unit_id"].astype(str).tolist()
            selected_unit_id = st.selectbox(
                "Select a blood unit",
                options=unit_options,
                key="manage_unit_id",
            )
            selected_rows = inventory_df.loc[
                inventory_df["unit_id"].astype(str) == selected_unit_id
            ]

            if selected_rows.empty:
                st.info("Select a unit to manage.")
            else:
                selected_row = selected_rows.iloc[0]
                current_status = str(selected_row["status"])
                current_expiry = pd.to_datetime(
                    selected_row["expiry_date"], errors="coerce"
                )
                collection_date_value = pd.to_datetime(
                    selected_row["collection_date"], errors="coerce"
                )

                default_expiry = (
                    max(date.today(), current_expiry.date())
                    if not pd.isna(current_expiry)
                    else date.today()
                )

                st.caption(
                    f"Current status: **{current_status}** · "
                    f"Current expiry: **{selected_row['expiry_date']}**"
                )

                new_expiry_date = st.date_input(
                    "New expiry date",
                    value=default_expiry,
                    min_value=date.today(),
                    key=f"expiry_update_{selected_unit_id}",
                )

                expiry_unchanged = (
                    not pd.isna(current_expiry)
                    and new_expiry_date == current_expiry.date()
                )

                update_col, delete_col = st.columns(2)

                with update_col:
                    update_clicked = st.button(
                        "Update Expiry",
                        type="primary",
                        use_container_width=True,
                        disabled=(
                            current_status != "AVAILABLE" or expiry_unchanged
                        ),
                        key="update_unit_expiry",
                    )

                with delete_col:
                    confirm_delete = st.checkbox(
                        f"Confirm deletion of {selected_unit_id}",
                        key=f"confirm_delete_{selected_unit_id}",
                    )
                    delete_clicked = st.button(
                        "Delete Unit",
                        use_container_width=True,
                        disabled=not confirm_delete,
                        key="delete_inventory_unit",
                    )

                if update_clicked:
                    try:
                        if pd.isna(collection_date_value):
                            raise ValueError(
                                "The unit's collection date is invalid."
                            )
                        if new_expiry_date <= collection_date_value.date():
                            raise ValueError(
                                "Expiry date must be after collection date."
                            )
                        if new_expiry_date < date.today():
                            raise ValueError(
                                "Expiry date cannot be in the past."
                            )

                        output = run_inventory_cli(
                            "update-expiry",
                            selected_unit_id,
                            new_expiry_date.isoformat(),
                        )
                        expect_cli_token(output, f"UPDATED|{selected_unit_id}")

                        queue_flash(
                            "success",
                            f"Expiry updated for {selected_unit_id} to "
                            f"{new_expiry_date.isoformat()}.",
                        )
                        st.rerun()
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Expiry update failed: {exc}")

                if delete_clicked:
                    try:
                        output = run_inventory_cli("delete", selected_unit_id)
                        expect_cli_token(output, f"DELETED|{selected_unit_id}")

                        queue_flash(
                            "success",
                            f"Blood unit {selected_unit_id} was deleted.",
                        )
                        st.session_state.pop("manage_unit_id", None)
                        st.session_state.pop(
                            f"confirm_delete_{selected_unit_id}", None
                        )
                        st.rerun()
                    except Exception as exc:  # noqa: BLE001
                        st.error(
                            "Deletion was rejected or failed. Units with "
                            "transaction history must be preserved."
                        )
                        st.caption(f"Details: {exc}")

    except Exception as exc:  # noqa: BLE001
        st.error("Unable to load inventory from hera_test.")
        st.caption(f"Details: {exc}")


# ---------------------------------------------------------------------
# TAB 2 — Register blood unit
# ---------------------------------------------------------------------

with tab_register:
    st.subheader("Register Blood Unit")
    st.caption(
        "Register a verified blood unit at an active hospital. The "
        "registration request is sent to the C++ inventory CLI, which "
        "writes to `hera_test`."
    )

    try:
        active_hospitals = fetch_test_active_hospitals()
        registered_groups = fetch_test_blood_groups()

        if not active_hospitals:
            st.warning("No active hospitals are available.")
        elif not registered_groups:
            st.warning("No blood groups are configured.")
        else:
            hospital_options = {
                f'{h["hospital_code"]} — {h["hospital_name"]}': h["hospital_id"]
                for h in active_hospitals
            }
            group_options = {
                g["blood_group"]: g["blood_group_id"]
                for g in registered_groups
            }

            with st.form("register_blood_unit_form", clear_on_submit=False):
                col1, col2 = st.columns(2)

                with col1:
                    selected_hospital = st.selectbox(
                        "Hospital", options=list(hospital_options.keys())
                    )
                    unit_id = st.text_input(
                        "Blood unit ID",
                        max_chars=50,
                        help="Enter the actual unique identifier of the blood unit.",
                    )
                    selected_group = st.selectbox(
                        "Blood group", options=list(group_options.keys())
                    )
                    collection_date_input = st.date_input(
                        "Collection date",
                        value=date.today(),
                        max_value=date.today(),
                    )

                with col2:
                    expiry_date_input = st.date_input(
                        "Expiry date",
                        value=date.today(),
                        min_value=date.today(),
                    )
                    fridge_id = st.text_input("Fridge ID (optional)")
                    shelf_id = st.text_input("Shelf ID (optional)")
                    slot_number = st.number_input(
                        "Slot number (0 means unspecified)",
                        min_value=0,
                        step=1,
                        value=0,
                    )
                    donor_id = st.text_input("Donor ID (optional)")

                submitted = st.form_submit_button(
                    "Register Blood Unit",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                try:
                    cleaned_unit_id = unit_id.strip()
                    if not cleaned_unit_id:
                        raise ValueError("Blood unit ID is required.")
                    if expiry_date_input <= collection_date_input:
                        raise ValueError(
                            "Expiry date must be after the collection date."
                        )
                    if collection_date_input > date.today():
                        raise ValueError(
                            "Collection date cannot be in the future."
                        )
                    if expiry_date_input < date.today():
                        raise ValueError(
                            "Expiry date cannot be in the past."
                        )

                    output = run_inventory_cli(
                        "create",
                        cleaned_unit_id,
                        hospital_options[selected_hospital],
                        group_options[selected_group],
                        selected_group,
                        collection_date_input.isoformat(),
                        expiry_date_input.isoformat(),
                        fridge_id.strip() or "UNSPECIFIED",
                        shelf_id.strip() or "UNSPECIFIED",
                        int(slot_number),
                        donor_id.strip() or "UNSPECIFIED",
                    )
                    expect_cli_token(output, f"CREATED|{cleaned_unit_id}")

                    queue_flash(
                        "success",
                        f"Blood unit {cleaned_unit_id} was registered "
                        "successfully in hera_test.",
                    )
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:  # noqa: BLE001
                    st.error("Registration failed or was not confirmed.")
                    st.caption(f"Details: {exc}")

    except Exception as exc:  # noqa: BLE001
        st.error("Unable to load registration options.")
        st.caption(f"Details: {exc}")


# ---------------------------------------------------------------------
# TAB 3 — Historical analytics
# ---------------------------------------------------------------------

with tab_analytics:
    st.subheader("Historical Inventory Analytics")
    st.caption(
        "Charts and metrics use the historical synthetic 2025 dataset, "
        "not the live or test MySQL inventory."
    )

    if history_error is not None:
        st.error(f"Historical dataset unavailable: {history_error}")
    elif analytics_problem:
        st.warning(analytics_problem)
    else:
        # --- KPI snapshot ------------------------------------------------
        total_stock = latest_snapshot["closing_stock"].sum()
        total_received = filtered_df["units_received"].sum()
        total_requested = filtered_df["units_requested"].sum()
        total_transfused = filtered_df["units_transfused"].sum()
        total_unfulfilled = filtered_df["unfulfilled_demand"].sum()
        total_expired = filtered_df["units_expired"].sum()

        st.caption(
            f"Latest recorded date in the selected data: "
            f"{latest_date:%d %B %Y}"
        )
        metric_row(
            [
                ("Recorded closing stock", f"{total_stock:,.0f} units"),
                ("Units received", f"{total_received:,.0f}"),
                ("Units transfused", f"{total_transfused:,.0f}"),
            ]
        )
        metric_row(
            [
                ("Units requested", f"{total_requested:,.0f}"),
                ("Unfulfilled demand", f"{total_unfulfilled:,.0f}"),
                ("Units expired", f"{total_expired:,.0f}"),
            ]
        )

        st.divider()

        # --- Stock by blood group ---------------------------------------
        st.subheader("Stock by Blood Group")
        stock_by_group = (
            latest_snapshot.groupby("blood_group", as_index=False)
            .agg(
                closing_stock=("closing_stock", "sum"),
                unfulfilled_demand=("unfulfilled_demand", "sum"),
            )
            .sort_values("blood_group")
        )
        fig = px.bar(
            stock_by_group,
            x="blood_group",
            y="closing_stock",
            color="blood_group",
            title="Recorded Closing Stock by Blood Group",
            labels={
                "blood_group": "Blood group",
                "closing_stock": "Recorded units",
            },
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            "Recorded stock totals on the latest available date within the "
            "selected period, not verified live availability."
        )

        # --- Hospital-level inventory -----------------------------------
        st.subheader("Hospital Inventory")
        hospital_summary = (
            latest_snapshot.groupby("hospital_id", as_index=False)
            .agg(
                recorded_stock=("closing_stock", "sum"),
                unfulfilled_demand=("unfulfilled_demand", "sum"),
                expired_units=("units_expired", "sum"),
            )
            .sort_values("recorded_stock")
        )
        st.dataframe(
            hospital_summary,
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        # --- Movement over time -----------------------------------------
        st.subheader("Historical Inventory Movement")
        daily = (
            filtered_df.groupby("date", as_index=False)
            .agg(
                opening_stock=("opening_stock", "sum"),
                units_received=("units_received", "sum"),
                units_transfused=("units_transfused", "sum"),
                units_expired=("units_expired", "sum"),
                closing_stock=("closing_stock", "sum"),
            )
        )

        left, right = st.columns(2)

        with left:
            movement = daily.melt(
                id_vars="date",
                value_vars=[
                    "units_received",
                    "units_transfused",
                    "units_expired",
                ],
                var_name="movement",
                value_name="units",
            )
            fig = px.line(
                movement,
                x="date",
                y="units",
                color="movement",
                title="Daily Receipts, Transfusions and Expiry",
                labels={
                    "date": "Date",
                    "units": "Units",
                    "movement": "Movement",
                },
            )
            st.plotly_chart(fig, use_container_width=True)

        with right:
            fig = px.line(
                daily,
                x="date",
                y="closing_stock",
                title="Recorded End-of-Day Stock",
                labels={"date": "Date", "closing_stock": "Units"},
            )
            st.plotly_chart(fig, use_container_width=True)

        # --- Detailed records -------------------------------------------
        with st.expander("View detailed historical records"):
            st.dataframe(
                filtered_df.sort_values(
                    ["date", "hospital_id", "blood_group"]
                ),
                use_container_width=True,
                hide_index=True,
            )


# ---------------------------------------------------------------------
# TAB 4 — Attention required
# ---------------------------------------------------------------------

with tab_attention:
    st.subheader("Inventory Attention Required")
    st.caption(
        "Snapshot records flagged for zero stock or unfulfilled demand on "
        "the latest date within the selected filters."
    )

    if history_error is not None:
        st.error(f"Historical dataset unavailable: {history_error}")
    elif analytics_problem:
        st.warning(analytics_problem)
    else:
        attention = latest_snapshot[
            (latest_snapshot["closing_stock"] <= 0)
            | (latest_snapshot["unfulfilled_demand"] > 0)
        ].copy()

        if attention.empty:
            st.success(
                "No zero-stock or unfulfilled-demand records were found "
                "in this snapshot."
            )
        else:
            attention = attention.rename(
                columns={
                    "hospital_id": "Hospital",
                    "blood_group": "Blood group",
                    "closing_stock": "Recorded closing stock",
                    "unfulfilled_demand": "Unfulfilled demand on snapshot date",
                }
            )
            st.dataframe(
                attention[
                    [
                        "Hospital",
                        "Blood group",
                        "Recorded closing stock",
                        "Unfulfilled demand on snapshot date",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

        st.caption(
            "A zero-stock record is an inventory warning, not proof of an "
            "intraday stockout. Live shortage thresholds, expiry alerts, "
            "and redistribution recommendations will be developed separately."
        )