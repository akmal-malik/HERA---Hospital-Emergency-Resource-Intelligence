import os

import subprocess

import sys

from datetime import date, datetime

from pathlib import Path

import pandas as pd

import streamlit as st

from dotenv import load_dotenv

# ---------------------------------------------------------------------------

# Project bootstrapping

# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:

    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / "config" / ".env")

from python.database.db_connection import get_test_db_connection

from theme import apply_hera_theme

# ---------------------------------------------------------------------------

# Page configuration

# ---------------------------------------------------------------------------

st.set_page_config(

    page_title="HERA | C++ Engine & FEFO",

    page_icon="⚙️",

    layout="wide",

    initial_sidebar_state="collapsed",

)

apply_hera_theme()

# ---------------------------------------------------------------------------

# Constants

# ---------------------------------------------------------------------------

FEFO_EXECUTABLE = (

    PROJECT_ROOT / "cpp" / "blood_bank" / "build" / "fefo_selection"

)

INVENTORY_EXECUTABLE = (

    PROJECT_ROOT / "cpp" / "blood_bank" / "build" / "inventory_cli"

)

SS_LAST_RESERVATION = "hera_last_reservation"

SS_PREVIEW = "hera_fefo_preview"

SS_RESET_FORM = "hera_reset_form"

SS_TOAST_SUCCESS = "hera_toast_success"

URGENT_DAYS = 3

SOON_DAYS = 7

# ---------------------------------------------------------------------------

# Session-state housekeeping (must run before widgets are created)

# ---------------------------------------------------------------------------

if st.session_state.pop(SS_RESET_FORM, False):

    for key in (

        "fefo_request_reference",

        "fefo_request_notes",

        "fefo_request_confirm",

    ):

        st.session_state.pop(key, None)

if st.session_state.pop(SS_TOAST_SUCCESS, False):

    st.toast("Blood unit reserved successfully.", icon="✅")

# ---------------------------------------------------------------------------

# Database / engine helpers

# ---------------------------------------------------------------------------

def test_db_environment() -> dict:

    """Return an environment explicitly restricted to the development DB."""

    env = os.environ.copy()

    env["HERA_DB_NAME"] = "hera_test"

    return env

@st.cache_data(ttl=120, show_spinner=False)

def load_test_reference_data():

    """Read hospital and blood-group choices from the test database."""

    connection = get_test_db_connection()

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute(

            "SELECT hospital_id, hospital_name "

            "FROM hospitals ORDER BY hospital_id"

        )

        hospitals = cursor.fetchall()

        cursor.execute(

            "SELECT blood_group_id, blood_group "

            "FROM blood_groups ORDER BY blood_group_id"

        )

        blood_groups = cursor.fetchall()

        cursor.close()

        return hospitals, blood_groups

    finally:

        connection.close()

def load_test_inventory(hospital_id: int, blood_group: str):

    """Read test inventory for the currently selected hospital/group."""

    connection = get_test_db_connection()

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute(

            """

            SELECT

                unit_id,

                hospital_id,

                blood_group,

                collection_date,

                expiry_date,

                fridge_id,

                shelf_id,

                slot_number,

                status

            FROM blood_units

            WHERE hospital_id = %s

              AND blood_group = %s

              AND status = 'AVAILABLE'

              AND expiry_date >= CURRENT_DATE()

            ORDER BY expiry_date ASC, unit_id ASC

            """,

            (hospital_id, blood_group),

        )

        rows = cursor.fetchall()

        cursor.close()

        return rows

    finally:

        connection.close()

def load_test_lifecycle_data(hospital_id: int, blood_group: str):

    """Read reserved and transfused units with their audit references."""

    connection = get_test_db_connection()

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute(

            """

            SELECT

                bu.unit_id,

                bu.hospital_id,

                bu.blood_group,

                bu.collection_date,

                bu.expiry_date,

                bu.fridge_id,

                bu.shelf_id,

                bu.slot_number,

                bu.status,

                (

                    SELECT bt.reference_id

                    FROM blood_transactions bt

                    WHERE bt.unit_id = bu.unit_id

                      AND bt.hospital_id = bu.hospital_id

                      AND bt.transaction_type = 'RESERVATION'

                    ORDER BY bt.transaction_id DESC

                    LIMIT 1

                ) AS reference_id,

                (

                    SELECT bt.notes

                    FROM blood_transactions bt

                    WHERE bt.unit_id = bu.unit_id

                      AND bt.hospital_id = bu.hospital_id

                      AND bt.transaction_type = 'RESERVATION'

                    ORDER BY bt.transaction_id DESC

                    LIMIT 1

                ) AS transaction_notes

            FROM blood_units bu

            WHERE bu.hospital_id = %s

              AND bu.blood_group = %s

              AND bu.status = 'RESERVED'

            ORDER BY bu.expiry_date ASC, bu.unit_id ASC

            """,

            (hospital_id, blood_group),

        )

        reservations = cursor.fetchall()

        cursor.execute(

            """

            SELECT

                bu.unit_id,

                bu.hospital_id,

                bu.blood_group,

                bu.collection_date,

                bu.expiry_date,

                bu.fridge_id,

                bu.shelf_id,

                bu.slot_number,

                bu.status,

                (

                    SELECT bt.reference_id

                    FROM blood_transactions bt

                    WHERE bt.unit_id = bu.unit_id

                      AND bt.hospital_id = bu.hospital_id

                      AND bt.transaction_type = 'TRANSFUSION'

                    ORDER BY bt.transaction_id DESC

                    LIMIT 1

                ) AS reference_id,

                (

                    SELECT bt.transaction_date

                    FROM blood_transactions bt

                    WHERE bt.unit_id = bu.unit_id

                      AND bt.hospital_id = bu.hospital_id

                      AND bt.transaction_type = 'TRANSFUSION'

                    ORDER BY bt.transaction_id DESC

                    LIMIT 1

                ) AS transfusion_date

            FROM blood_units bu

            WHERE bu.hospital_id = %s

              AND bu.blood_group = %s

              AND bu.status = 'TRANSFUSED'

            ORDER BY bu.updated_at DESC, bu.unit_id ASC

            """,

            (hospital_id, blood_group),

        )

        transfused = cursor.fetchall()

        cursor.close()

        return reservations, transfused

    finally:

        connection.close()

def run_cpp_fefo(hospital_id: int, blood_group: str):

    """Run the read-only C++ FEFO selector against hera_test."""

    if not FEFO_EXECUTABLE.is_file():

        raise FileNotFoundError(

            f"C++ FEFO executable not found: {FEFO_EXECUTABLE}. "

            "Build it using CMake first."

        )

    result = subprocess.run(

        [str(FEFO_EXECUTABLE), str(hospital_id), blood_group],

        cwd=str(PROJECT_ROOT),

        env=test_db_environment(),

        capture_output=True,

        text=True,

        timeout=20,

        check=False,

    )

    if result.returncode != 0:

        details = result.stderr.strip() or result.stdout.strip()

        raise RuntimeError(

            details or f"C++ selector exited with code {result.returncode}"

        )

    lines = [line.strip() for line in result.stdout.splitlines()]

    selected_line = next(

        (line for line in reversed(lines)

         if line.startswith("FEFO_SELECTED|")),

        None,

    )

    if selected_line:

        fields = selected_line.split("|")

        if len(fields) != 8:

            raise RuntimeError(

                "C++ selector returned an unexpected result format."

            )

        return {

            "unit_id": fields[1],

            "hospital_id": int(fields[2]),

            "blood_group": fields[3],

            "expiry_date": fields[4],

            "fridge_id": fields[5],

            "shelf_id": fields[6],

            "slot_number": int(fields[7]),

        }

    if "NO_ELIGIBLE_UNIT" in lines:

        return None

    raise RuntimeError(

        "The C++ selector returned no recognized result. "

        "Check its output and database connection."

    )

def run_cpp_request(

    hospital_id: int,

    blood_group: str,

    reference_id: str,

    notes: str,

):

    """Reserve one FEFO-selected unit using the C++ CLI in hera_test."""

    if not INVENTORY_EXECUTABLE.is_file():

        raise FileNotFoundError(

            f"C++ inventory CLI not found: {INVENTORY_EXECUTABLE}. "

            "Build the inventory_cli target first."

        )

    result = subprocess.run(

        [

            str(INVENTORY_EXECUTABLE),

            "request",

            str(hospital_id),

            blood_group,

            reference_id,

            notes,

        ],

        cwd=str(PROJECT_ROOT),

        env=test_db_environment(),

        capture_output=True,

        text=True,

        timeout=30,

        check=False,

    )

    stdout_lines = [line.strip() for line in result.stdout.splitlines()]

    reserved_line = next(

        (line for line in reversed(stdout_lines)

         if line.startswith("RESERVED|")),

        None,

    )

    if reserved_line:

        fields = reserved_line.split("|")

        if len(fields) != 8:

            raise RuntimeError(

                "C++ request returned an unexpected result format."

            )

        return {

            "status": "RESERVED",

            "unit_id": fields[1],

            "hospital_id": int(fields[2]),

            "blood_group": fields[3],

            "expiry_date": fields[4],

            "fridge_id": fields[5],

            "shelf_id": fields[6],

            "slot_number": int(fields[7]),

            "reference_id": reference_id,

        }

    if "NO_ELIGIBLE_UNIT" in stdout_lines:

        return None

    details = "\n".join(

        part.strip() for part in (result.stderr, result.stdout) if part.strip()

    )

    raise RuntimeError(

        details or f"C++ request exited with code {result.returncode}"

    )

def run_cpp_release(

    unit_id: str,

    hospital_id: int,

    reference_id: str,

    notes: str,

):

    """Release a reservation through the C++ CLI in hera_test."""

    if not INVENTORY_EXECUTABLE.is_file():

        raise FileNotFoundError(

            f"C++ inventory CLI not found: {INVENTORY_EXECUTABLE}. "

            "Build the inventory_cli target first."

        )

    result = subprocess.run(

        [

            str(INVENTORY_EXECUTABLE),

            "release",

            unit_id,

            str(hospital_id),

            reference_id,

            notes,

        ],

        cwd=str(PROJECT_ROOT),

        env=test_db_environment(),

        capture_output=True,

        text=True,

        timeout=30,

        check=False,

    )

    output_lines = [

        line.strip() for line in result.stdout.splitlines()

    ]

    released_line = next(

        (

            line for line in reversed(output_lines)

            if line.startswith("RELEASED|")

        ),

        None,

    )

    if result.returncode == 0 and released_line:

        fields = released_line.split("|")

        if len(fields) != 4:

            raise RuntimeError(

                "C++ release returned an unexpected result format."

            )

        return {

            "unit_id": fields[1],

            "hospital_id": int(fields[2]),

            "reference_id": fields[3],

        }

    details = "\n".join(

        part.strip()

        for part in (result.stderr, result.stdout)

        if part.strip()

    )

    raise RuntimeError(

        details or f"C++ release exited with code {result.returncode}"

    )


def run_cpp_complete(

    unit_id: str,

    hospital_id: int,

    reference_id: str,

    notes: str,

):

    """Complete a reserved-unit transfusion through the C++ CLI in hera_test."""

    if not INVENTORY_EXECUTABLE.is_file():

        raise FileNotFoundError(

            f"C++ inventory CLI not found: {INVENTORY_EXECUTABLE}. "

            "Build the inventory_cli target first."

        )

    result = subprocess.run(

        [

            str(INVENTORY_EXECUTABLE),

            "complete",

            unit_id,

            str(hospital_id),

            reference_id,

            notes,

        ],

        cwd=str(PROJECT_ROOT),

        env=test_db_environment(),

        capture_output=True,

        text=True,

        timeout=30,

        check=False,

    )

    output_lines = [line.strip() for line in result.stdout.splitlines()]

    completed_line = next(

        (line for line in reversed(output_lines) if line.startswith("TRANSFUSED|")),

        None,

    )

    if result.returncode == 0 and completed_line:

        fields = completed_line.split("|")

        if len(fields) != 4:

            raise RuntimeError("C++ completion returned an unexpected result format.")

        return {

            "unit_id": fields[1],

            "hospital_id": int(fields[2]),

            "reference_id": fields[3],

        }

    details = "\n".join(

        part.strip() for part in (result.stderr, result.stdout) if part.strip()

    )

    raise RuntimeError(

        details or f"C++ completion exited with code {result.returncode}"

    )


# ---------------------------------------------------------------------------

# Small UI utilities

# ---------------------------------------------------------------------------

def days_until(value) -> int:

    """Return integer days from today until `value` (date / datetime / str)."""

    if isinstance(value, str):

        value = date.fromisoformat(value)

    if isinstance(value, datetime):

        value = value.date()

    return (value - date.today()).days

def urgency_badge(days: int) -> str:

    if days <= URGENT_DAYS:

        return "🔴 Critical"

    if days <= SOON_DAYS:

        return "🟠 Soon"

    return "🟢 OK"

def format_location(record: dict) -> str:

    parts = []

    if record.get("fridge_id"):

        parts.append(f"Fridge {record['fridge_id']}")

    if record.get("shelf_id"):

        parts.append(f"Shelf {record['shelf_id']}")

    if record.get("slot_number") is not None:

        parts.append(f"Slot {record['slot_number']}")

    return " · ".join(parts)

def render_reservation_banner(reservation: dict) -> None:

    with st.container(border=True):

        head_left, head_right = st.columns([6, 1])

        with head_left:

            st.markdown("#### ✅ Request fulfilled — blood unit reserved")

        with head_right:

            if st.button(

                "Dismiss",

                key="dismiss_reservation",

                use_container_width=True,

            ):

                st.session_state.pop(SS_LAST_RESERVATION, None)

                st.rerun()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Reserved unit", reservation["unit_id"])

        c2.metric("Blood group", reservation["blood_group"])

        c3.metric("Expiry date", reservation["expiry_date"])

        c4.metric("Reference", reservation["reference_id"])

        location = format_location(reservation)

        if location:

            st.caption(f"📍 {location}")

        st.info(

            "**Status: RESERVED.** This unit is held for the request and is "

            "no longer available for another request. Reservation is not the "

            "same as a completed transfusion."

        )

def render_preview_card(preview: dict) -> None:

    days_left = days_until(preview["expiry_date"])

    with st.container(border=True):

        st.success("Recommended unit — earliest eligible expiry")

        st.markdown("##### 🎯 FEFO recommendation")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Recommended unit", preview["unit_id"])

        c2.metric("Blood group", preview["blood_group"])

        c3.metric("Expiry date", preview["expiry_date"])

        c4.metric("Days until expiry", days_left)

        location = format_location(preview)

        if location:

            st.caption(f"📍 Storage location: {location}")

        st.markdown(
            "**Why this unit?** The C++ FEFO engine checks eligible, "
            "available units for the selected hospital and blood group, "
            "groups inventory by blood group using its `unordered_map`, "
            "and uses the expiry-ordered `priority_queue` to select the "
            "earliest-expiring eligible unit first."
        )

        st.info(
            "Recommendation only: this preview does not reserve the unit. "
            "Submit **Request a blood unit** below to run the transactional "
            "reservation workflow."
        )

# ---------------------------------------------------------------------------

# Header

# ---------------------------------------------------------------------------

st.title("⚙️ C++ Engine & FEFO")

st.caption(

    "Development database: `hera_test` · C++ priority queue · "

    "First Expiry, First Out"

)

st.warning(

    "**Development environment.** This page reads from and reserves units "

    "in `hera_test` only — it never touches the main HERA database."

)

# Persistent confirmation of the last successful reservation.

if SS_LAST_RESERVATION in st.session_state:

    render_reservation_banner(st.session_state[SS_LAST_RESERVATION])

    st.divider()

with st.expander("🔧 How the C++ engine works", expanded=False):

    st.code(

        """unordered_map<

    string,

    priority_queue<BloodUnit, vector<BloodUnit>, CompareBloodUnits>

> inventory;""",

        language="cpp",

    )

    st.write(

        "The `unordered_map` indexes inventory by blood group. Each priority "

        "queue places the earliest-expiring eligible unit at the top. "

        "Reservation is committed by the C++ repository in a database "

        "transaction."

    )

    st.caption(

        "Hash-map lookup is O(1) on average; priority-queue insertion and "

        "removal are O(log n)."

    )

# ---------------------------------------------------------------------------

# Load reference data

# ---------------------------------------------------------------------------

try:

    hospitals, blood_groups = load_test_reference_data()

except Exception as error:

    st.error(f"Could not load reference data from `hera_test`: {error}")

    st.stop()

if not hospitals:

    st.warning("No hospitals were found in `hera_test`.")

    st.stop()

if not blood_groups:

    st.warning("No blood groups were found in `hera_test`.")

    st.stop()

hospital_labels = {

    f"{row['hospital_name']} · ID {row['hospital_id']}":

        int(row["hospital_id"])

    for row in hospitals

}

group_options = [row["blood_group"] for row in blood_groups]

# ---------------------------------------------------------------------------

# 1 · Selection

# ---------------------------------------------------------------------------

st.subheader("1 · Choose hospital and blood group")

sel_col1, sel_col2 = st.columns(2)

with sel_col1:

    selected_hospital_label = st.selectbox(

        "Hospital",

        options=list(hospital_labels.keys()),

        key="fefo_hospital",

    )

with sel_col2:

    selected_group = st.selectbox(

        "Blood group",

        options=group_options,

        key="fefo_blood_group",

    )

hospital_id = hospital_labels[selected_hospital_label]

# ---------------------------------------------------------------------------

# Inventory snapshot

# ---------------------------------------------------------------------------

try:

    inventory_rows = load_test_inventory(hospital_id, selected_group)

except Exception as error:

    st.error(f"Could not load inventory from `hera_test`: {error}")

    st.stop()

# KPI row

metric_cols = st.columns(4)

metric_cols[0].metric("Hospital ID", hospital_id)

metric_cols[1].metric("Eligible units", len(inventory_rows))

if inventory_rows:

    soonest = inventory_rows[0]

    soonest_days = days_until(soonest["expiry_date"])

    metric_cols[2].metric("Soonest expiry", str(soonest["expiry_date"]))

    metric_cols[3].metric(

        "Days to expiry",

        soonest_days,

        delta=urgency_badge(soonest_days),

        delta_color="off",

    )

else:

    metric_cols[2].metric("Soonest expiry", "—")

    metric_cols[3].metric("Days to expiry", "—")

# ---------------------------------------------------------------------------

# 2 · Inventory table

# ---------------------------------------------------------------------------

table_header_left, table_header_right = st.columns([4, 1])

with table_header_left:

    st.subheader("2 · Eligible inventory")

    st.caption(

        "Available, unexpired units — sorted by expiry date (FEFO order)."

    )

with table_header_right:

    if st.button(

        "🔄 Refresh",

        use_container_width=True,

        key="refresh_inventory",

    ):

        st.rerun()

if inventory_rows:

    display_rows = []

    for row in inventory_rows:

        row_days = days_until(row["expiry_date"])

        display_rows.append(

            {

                "Unit ID": row["unit_id"],

                "Blood group": row["blood_group"],

                "Expiry date": str(row["expiry_date"]),

                "Days left": row_days,

                "Urgency": urgency_badge(row_days),

                "Fridge": row.get("fridge_id") or "—",

                "Shelf": row.get("shelf_id") or "—",

                "Slot": row.get("slot_number") or 0,

                "Status": row["status"],

            }

        )

    df = pd.DataFrame(display_rows)

    st.dataframe(

        df,

        use_container_width=True,

        hide_index=True,

        column_config={

            "Days left": st.column_config.NumberColumn(

                "Days left", format="%d d"

            ),

            "Slot": st.column_config.NumberColumn("Slot", format="%d"),

        },

    )

    st.caption(

        f"Showing **{len(inventory_rows)}** eligible unit"

        f"{'s' if len(inventory_rows) != 1 else ''}."

    )

else:

    st.info(

        "No available, unexpired units were found for this hospital and "

        "blood group in `hera_test`."

    )

st.divider()

# ---------------------------------------------------------------------------

# 3 · FEFO recommendation (read-only)

# ---------------------------------------------------------------------------

st.subheader("3 · FEFO recommendation")

st.write(
    "Find the available blood unit that should be used first under "
    "First Expiry, First Out (FEFO). The recommendation is calculated by "
    "the C++ engine for the selected hospital and blood group."
)

with st.container(border=True):

    st.markdown("##### How the recommendation is calculated")

    st.markdown(
        "1. Read available, unexpired units for the selected hospital and blood group.\n"
        "2. Use the C++ `unordered_map` to access inventory grouped by blood group.\n"
        "3. Use the expiry-ordered `priority_queue` to select the eligible unit with the nearest expiry date.\n"
        "4. Display the recommended unit and its storage location without reserving or changing its status."
    )

if st.button(

    "🔎 Find recommended unit",

    type="primary",

    use_container_width=True,

    key="preview_fefo",

):

    with st.spinner("Checking available inventory with the C++ FEFO engine…"):

        try:

            selected_unit = run_cpp_fefo(hospital_id, selected_group)

        except Exception as error:

            st.session_state.pop(SS_PREVIEW, None)

            st.error(f"FEFO recommendation failed: {error}")

        else:

            if selected_unit is None:

                st.session_state.pop(SS_PREVIEW, None)

                st.warning(
                    "No eligible available unit was found for this hospital "
                    "and blood group."
                )

            else:

                st.session_state[SS_PREVIEW] = {

                    **selected_unit,

                    "_key": (hospital_id, selected_group),

                }

preview = st.session_state.get(SS_PREVIEW)

if preview and preview.get("_key") == (hospital_id, selected_group):

    render_preview_card(preview)

# ---------------------------------------------------------------------------

# 4 · Request form

# ---------------------------------------------------------------------------

st.subheader("4 · Request a blood unit")

st.write(

    "Submitting a request asks the C++ engine to select the "

    "earliest-expiring eligible unit and reserve it transactionally in "

    "`hera_test`."

)

with st.form("hera_fefo_request_form"):

    request_reference = st.text_input(

        "Request / reference ID",

        placeholder="e.g. HERA-REQ-2026-001",

        max_chars=100,

        key="fefo_request_reference",

    ).strip()

    request_notes = st.text_area(

        "Request notes",

        placeholder="Purpose or internal request details",

        max_chars=500,

        key="fefo_request_notes",

    ).strip()

    confirm_request = st.checkbox(

        "I understand this will reserve one unit in `hera_test`.",

        key="fefo_request_confirm",

    )

    submitted = st.form_submit_button(

        "🩸 Submit blood request",

        type="primary",

        use_container_width=True,

    )

if submitted:

    errors = []

    if not request_reference:

        errors.append("Enter a request / reference ID before submitting.")

    elif "|" in request_reference or "\n" in request_reference:

        errors.append(

            "The reference ID must not contain pipes (`|`) or newlines."

        )

    if "|" in request_notes or "\n" in request_notes:

        errors.append(

            "Notes must be a single line and must not contain `|`."

        )

    if not confirm_request:

        errors.append(

            "Please confirm that you understand a unit will be reserved."

        )

    if errors:

        for message in errors:

            st.error(message)

    else:

        with st.spinner("Selecting and reserving the FEFO unit…"):

            try:

                request_result = run_cpp_request(

                    hospital_id,

                    selected_group,

                    request_reference,

                    request_notes or "No additional notes",

                )

            except Exception as error:

                st.error(f"Request failed: {error}")

            else:

                if request_result is None:

                    st.warning(

                        "**Request not fulfilled.** No eligible unit could "

                        "be reserved for this selection. No reservation was "

                        "recorded for this attempt."

                    )

                else:

                    # Store the confirmation, flag the form for reset, and

                    # rerun so the inventory table reflects the new state.

                    st.session_state[SS_LAST_RESERVATION] = request_result

                    st.session_state[SS_RESET_FORM] = True

                    st.session_state[SS_TOAST_SUCCESS] = True

                    st.rerun()

# ---------------------------------------------------------------------------

# 5 · Inventory lifecycle

# ---------------------------------------------------------------------------

st.divider()

st.subheader("5 · Inventory lifecycle")

st.caption(

    "Current inventory states and audit references from the development "

    "database `hera_test`."

)

try:

    reservations, transfused = load_test_lifecycle_data(

        hospital_id,

        selected_group,

    )

except Exception as error:

    st.error(f"Could not load lifecycle records: {error}")

else:

    available_tab, reserved_tab, transfused_tab = st.tabs(

        [

            "🟢 Available",

            "🟠 Pending reservations",

            "🔵 Transfused history",

        ]

    )

    with available_tab:

        st.metric("Eligible available units", len(inventory_rows))

        if inventory_rows:

            available_df = pd.DataFrame([

                {

                    "Unit ID": row["unit_id"],

                    "Expiry date": str(row["expiry_date"]),

                    "Fridge": row.get("fridge_id") or "—",

                    "Shelf": row.get("shelf_id") or "—",

                    "Slot": row.get("slot_number") or "—",

                    "Status": row["status"],

                }

                for row in inventory_rows

            ])

            st.dataframe(

                available_df,

                use_container_width=True,

                hide_index=True,

            )

        else:

            st.info("No eligible available units for this selection.")

    with reserved_tab:
        st.metric("Pending reservations", len(reservations))

        if reservations:
            reserved_df = pd.DataFrame([
                {
                    "Unit ID": row["unit_id"],
                    "Reference ID": row.get("reference_id") or "—",
                    "Expiry date": str(row["expiry_date"]),
                    "Notes": row.get("transaction_notes") or "—",
                    "Status": row["status"],
                }
                for row in reservations
            ])
            st.dataframe(
                reserved_df,
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("#### Complete a transfusion")
            st.caption(
                "Use only after an authorized clinical professional has confirmed "
                "that the transfusion was completed. This development page operates "
                "on hera_test."
            )
            completion_options = {
                (
                    f"{row['unit_id']} · "
                    f"Ref: {row.get('reference_id') or '—'}"
                ): row
                for row in reservations
            }
            selected_completion_label = st.selectbox(
                "Select reserved unit to complete",
                options=list(completion_options.keys()),
                key="complete_selected_reservation",
            )
            selected_completion = completion_options[selected_completion_label]
            st.caption(
                f"Unit expiry: {selected_completion['expiry_date']} · "
                f"Hospital ID: {selected_completion['hospital_id']}"
            )

            with st.form("hera_complete_transfusion_form"):
                completion_operator = st.text_input(
                    "Staff / operator identifier",
                    max_chars=100,
                    key="completion_operator",
                ).strip()
                completion_reference = st.text_input(
                    "Transfusion reference ID",
                    placeholder="e.g. HERA-TRANSFUSION-2026-001",
                    max_chars=100,
                    key="completion_reference",
                ).strip()
                completion_notes = st.text_area(
                    "Confirmation notes",
                    placeholder="Record the authorized confirmation details",
                    max_chars=400,
                    key="completion_notes",
                ).strip()
                confirm_completion = st.checkbox(
                    "I confirm the transfusion was completed and authorized.",
                    key="confirm_transfusion_completion",
                )
                completion_submitted = st.form_submit_button(
                    "Complete transfusion",
                    type="primary",
                    use_container_width=True,
                )

            if completion_submitted:
                completion_errors = []
                if not completion_operator:
                    completion_errors.append("Enter the staff/operator identifier.")
                if not completion_reference:
                    completion_errors.append("Enter a transfusion reference ID.")
                if not completion_notes:
                    completion_errors.append("Enter confirmation notes.")
                if any(
                    "|" in value or "\n" in value
                    for value in (
                        completion_operator, completion_reference, completion_notes
                    )
                ):
                    completion_errors.append(
                        "Fields must not contain pipes (|) or newlines."
                    )
                if not confirm_completion:
                    completion_errors.append(
                        "Confirm the completed transfusion before proceeding."
                    )

                if completion_errors:
                    for message in completion_errors:
                        st.error(message)
                else:
                    audit_notes = (
                        f"Operator: {completion_operator}; "
                        f"Confirmation: {completion_notes}"
                    )
                    with st.spinner("Completing transfusion through C++…"):
                        try:
                            completion_result = run_cpp_complete(
                                selected_completion["unit_id"],
                                hospital_id,
                                completion_reference,
                                audit_notes,
                            )
                        except Exception as error:
                            st.error(f"Transfusion completion failed: {error}")
                        else:
                            st.session_state["hera_last_completion"] = {
                                **completion_result,
                                "operator": completion_operator,
                                "notes": completion_notes,
                            }
                            st.rerun()

            last_completion = st.session_state.get("hera_last_completion")
            if last_completion:
                st.success(
                    f"Transfusion completed: {last_completion['unit_id']} · "
                    f"Reference: {last_completion['reference_id']}"
                )
                st.caption(
                    f"Operator: {last_completion['operator']} · "
                    f"Confirmation: {last_completion['notes']}"
                )

            st.divider()
            st.markdown("#### Release a reservation")
            reservation_options = {
                (
                    f"{row['unit_id']} · "
                    f"Ref: {row.get('reference_id') or '—'}"
                ): row
                for row in reservations
            }
            selected_reservation_label = st.selectbox(
                "Select reserved unit",
                options=list(reservation_options.keys()),
                key="release_selected_reservation",
            )
            selected_reservation = reservation_options[selected_reservation_label]

            st.caption(
                f"Unit expiry: {selected_reservation['expiry_date']} · "
                f"Hospital ID: {selected_reservation['hospital_id']}"
            )

            with st.form("hera_release_reservation_form"):
                release_operator = st.text_input(
                    "Staff / operator identifier",
                    max_chars=100,
                    key="release_operator",
                ).strip()
                release_reference = st.text_input(
                    "Release reference ID",
                    placeholder="e.g. HERA-RELEASE-2026-001",
                    max_chars=100,
                    key="release_reference",
                ).strip()
                release_reason = st.text_area(
                    "Reason for release",
                    placeholder="Explain why this reservation is being cancelled",
                    max_chars=400,
                    key="release_reason",
                ).strip()
                confirm_release = st.checkbox(
                    "I confirm this reservation should be released.",
                    key="confirm_release",
                )
                release_submitted = st.form_submit_button(
                    "Release reservation",
                    type="primary",
                    use_container_width=True,
                )

            if release_submitted:
                release_errors = []
                if not release_operator:
                    release_errors.append("Enter the staff/operator identifier.")
                if not release_reference:
                    release_errors.append("Enter a release reference ID.")
                if not release_reason:
                    release_errors.append("Enter a reason for releasing the reservation.")
                if any(
                    "|" in value or "\n" in value
                    for value in (release_operator, release_reference, release_reason)
                ):
                    release_errors.append(
                        "Fields must not contain pipes (|) or newlines."
                    )
                if not confirm_release:
                    release_errors.append("Confirm the release before proceeding.")

                if release_errors:
                    for message in release_errors:
                        st.error(message)
                else:
                    audit_notes = (
                        f"Operator: {release_operator}; Reason: {release_reason}"
                    )
                    with st.spinner("Releasing reservation through C++…"):
                        try:
                            release_result = run_cpp_release(
                                selected_reservation["unit_id"],
                                hospital_id,
                                release_reference,
                                audit_notes,
                            )
                        except Exception as error:
                            st.error(f"Release failed: {error}")
                        else:
                            st.session_state["hera_last_release"] = {
                                **release_result,
                                "operator": release_operator,
                                "reason": release_reason,
                            }
                            st.rerun()
        else:
            st.info("No reserved units for this selection.")

        last_release = st.session_state.get("hera_last_release")
        if last_release:
            st.success(
                f"Reservation released: {last_release['unit_id']} · "
                f"Reference: {last_release['reference_id']}"
            )
            st.caption(
                f"Operator: {last_release['operator']} · "
                f"Reason: {last_release['reason']}"
            )

    with transfused_tab:

        st.metric("Completed transfusions", len(transfused))

        if transfused:

            transfused_df = pd.DataFrame([

                {

                    "Unit ID": row["unit_id"],

                    "Reference ID": row.get("reference_id") or "—",

                    "Transfusion date": (

                        str(row["transfusion_date"])

                        if row.get("transfusion_date")

                        else "—"

                    ),

                    "Expiry date": str(row["expiry_date"]),

                    "Status": row["status"],

                }

                for row in transfused

            ])

            st.dataframe(

                transfused_df,

                use_container_width=True,

                hide_index=True,

            )

        else:

            st.info("No completed transfusions for this selection.")

# ---------------------------------------------------------------------------

# Footer

# ---------------------------------------------------------------------------

st.divider()

st.caption(

    "HERA prototype · FEFO preview is read-only; blood requests reserve "

    "units through the C++ engine. All operations on this page use "

    "`hera_test`."

)