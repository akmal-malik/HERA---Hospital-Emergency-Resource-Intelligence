"""HERA admin panel: read-only database overview and safe exports.

Development safety: this page connects only to hera_test. Destructive reset
operations are intentionally not implemented until the exact reset scope is
confirmed.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.database.db_connection import get_test_db_connection  # noqa: E402
from theme import apply_hera_theme  # noqa: E402

st.set_page_config(
    page_title="HERA | Admin Panel",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)
apply_hera_theme()

SAFE_DATABASE_NAME = "hera_test"


# ---------------------------------------------------------------------------
# Database helpers (unchanged)
# ---------------------------------------------------------------------------
def get_connection():
    """Use the project's test-only connection helper; never connect to HERA_DB."""
    return get_test_db_connection()


def load_database_overview():
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        current_database = cursor.fetchone()["database_name"]
        if current_database != SAFE_DATABASE_NAME:
            raise RuntimeError(
                f"Safety check failed: expected {SAFE_DATABASE_NAME}, "
                f"connected to {current_database!r}. No data was changed."
            )

        cursor.execute(
            """
            SELECT TABLE_NAME AS table_name, TABLE_ROWS AS estimated_rows
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
            """,
            (SAFE_DATABASE_NAME,),
        )
        tables = cursor.fetchall()
        counts = []
        for item in tables:
            table_name = item["table_name"]
            safe_name = table_name.replace("`", "``")
            cursor.execute(f"SELECT COUNT(*) AS row_count FROM `{safe_name}`")
            row = cursor.fetchone()
            counts.append(
                {"Table": table_name, "Rows": int(row["row_count"])}
            )
        cursor.close()
        return current_database, pd.DataFrame(counts)
    finally:
        connection.close()


def export_table_csv(table_name: str) -> bytes:
    """Export one verified table from the test database as UTF-8 CSV."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        current_database = cursor.fetchone()["database_name"]
        if current_database != SAFE_DATABASE_NAME:
            raise RuntimeError("Export blocked: database safety check failed.")

        cursor.execute(
            """
            SELECT TABLE_NAME AS table_name
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            """,
            (SAFE_DATABASE_NAME,),
        )
        allowed_tables = {row["table_name"] for row in cursor.fetchall()}
        if table_name not in allowed_tables:
            raise ValueError("Unknown table; export was blocked.")

        safe_name = table_name.replace("`", "``")
        cursor.execute(f"SELECT * FROM `{safe_name}`")
        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
        cursor.close()
        return pd.DataFrame(rows, columns=columns).to_csv(index=False).encode("utf-8-sig")
    finally:
        connection.close()


HOSPITAL_DEPENDENCIES = {
    "blood_transactions": ["hospital_id"],
    "blood_units": ["hospital_id"],
    "demand_history": ["hospital_id"],
    "forecasts": ["hospital_id"],
    "inter_hospital_transfers": ["source_hospital_id", "destination_hospital_id"],
    "inventory_recommendations": ["hospital_id"],
    "inventory_snapshots": ["hospital_id"],
    "redistribution_recommendations": ["source_hospital_id", "destination_hospital_id"],
}


def load_hospitals() -> pd.DataFrame:
    """Load hospital records from the guarded test database."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Hospital access blocked: database safety check failed.")
        cursor.execute(
            "SELECT hospital_id, hospital_code, hospital_name, hospital_type, "
            "city, state, contact_number, is_active, created_at, updated_at "
            "FROM hospitals ORDER BY hospital_id"
        )
        rows = cursor.fetchall()
        cursor.close()
        return pd.DataFrame(rows)
    finally:
        connection.close()


def hospital_dependency_counts(hospital_id: int) -> dict[str, int]:
    """Count records referencing a hospital without changing any data."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Dependency check blocked: database safety check failed.")
        counts = {}
        for table, columns in HOSPITAL_DEPENDENCIES.items():
            for column in columns:
                safe_table = table.replace("`", "``")
                safe_column = column.replace("`", "``")
                cursor.execute(
                    f"SELECT COUNT(*) AS row_count FROM `{safe_table}` "
                    f"WHERE `{safe_column}` = %s",
                    (hospital_id,),
                )
                count = int(cursor.fetchone()["row_count"])
                if count:
                    counts[f"{table}.{column}"] = count
        cursor.close()
        return counts
    finally:
        connection.close()


def set_hospital_active(hospital_id: int, is_active: bool) -> None:
    """Activate/deactivate a hospital only in hera_test."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        row = cursor.fetchone()
        database_name = row[0] if row else None
        if database_name != SAFE_DATABASE_NAME:
            raise RuntimeError("Status update blocked: database safety check failed.")
        cursor.execute(
            "UPDATE hospitals SET is_active = %s WHERE hospital_id = %s",
            (1 if is_active else 0, hospital_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            raise RuntimeError("Hospital was not found or its status did not change.")
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_hospital_if_unreferenced(hospital_id: int, expected_name: str) -> None:
    """Delete a hospital only if its name matches and no known references exist."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Delete blocked: database safety check failed.")
        connection.start_transaction()
        cursor.execute(
            "SELECT hospital_name FROM hospitals WHERE hospital_id = %s FOR UPDATE",
            (hospital_id,),
        )
        hospital = cursor.fetchone()
        if not hospital or hospital["hospital_name"] != expected_name:
            raise RuntimeError("Hospital ID/name confirmation did not match. Nothing was deleted.")

        dependencies = {}
        for table, columns in HOSPITAL_DEPENDENCIES.items():
            for column in columns:
                safe_table = table.replace("`", "``")
                safe_column = column.replace("`", "``")
                cursor.execute(
                    f"SELECT COUNT(*) AS row_count FROM `{safe_table}` "
                    f"WHERE `{safe_column}` = %s",
                    (hospital_id,),
                )
                count = int(cursor.fetchone()["row_count"])
                if count:
                    dependencies[f"{table}.{column}"] = count
        if dependencies:
            details = ", ".join(f"{key}: {value}" for key, value in dependencies.items())
            raise RuntimeError(
                "Deletion blocked because related records exist (" + details + "). "
                "Deactivate the hospital instead to preserve history."
            )

        cursor.execute("DELETE FROM hospitals WHERE hospital_id = %s", (hospital_id,))
        if cursor.rowcount != 1:
            raise RuntimeError("Hospital was not deleted; no matching row was found.")
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def load_hospital_inventory(hospital_id: int) -> pd.DataFrame:
    """Load every blood unit for one hospital from the guarded test database."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Inventory access blocked: database safety check failed.")
        cursor.execute(
            "SELECT unit_id, hospital_id, blood_group_id, blood_group, "
            "collection_date, expiry_date, status, fridge_id, shelf_id, "
            "slot_number, donor_id, created_at, updated_at "
            "FROM blood_units WHERE hospital_id = %s "
            "ORDER BY blood_group, expiry_date, unit_id",
            (hospital_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        return pd.DataFrame(rows)
    finally:
        connection.close()


def blood_unit_dependencies(unit_id: str) -> dict[str, int]:
    """Find and count foreign-key records that reference a blood unit."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Dependency check blocked: database safety check failed.")
        cursor.execute(
            "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name "
            "FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE REFERENCED_TABLE_SCHEMA = %s "
            "AND REFERENCED_TABLE_NAME = 'blood_units' "
            "AND REFERENCED_COLUMN_NAME = 'unit_id'",
            (SAFE_DATABASE_NAME,),
        )
        references = cursor.fetchall()
        counts = {}
        for ref in references:
            table = ref["table_name"]
            column = ref["column_name"]
            safe_table = table.replace("`", "``")
            safe_column = column.replace("`", "``")
            cursor.execute(
                f"SELECT COUNT(*) AS row_count FROM `{safe_table}` "
                f"WHERE `{safe_column}` = %s",
                (unit_id,),
            )
            count = int(cursor.fetchone()["row_count"])
            if count:
                counts[f"{table}.{column}"] = count
        cursor.close()
        return counts
    finally:
        connection.close()


def load_blood_unit_dependency_details(unit_id: str) -> dict[str, pd.DataFrame]:
    """Return actual linked rows for a unit, using only FK metadata from hera_test."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Linked-record inspection blocked: database safety check failed.")
        cursor.execute(
            "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name "
            "FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE REFERENCED_TABLE_SCHEMA = %s "
            "AND REFERENCED_TABLE_NAME = 'blood_units' "
            "AND REFERENCED_COLUMN_NAME = 'unit_id' "
            "ORDER BY TABLE_NAME, COLUMN_NAME",
            (SAFE_DATABASE_NAME,),
        )
        references = cursor.fetchall()
        details = {}
        for ref in references:
            table = ref["table_name"]
            column = ref["column_name"]
            safe_table = table.replace("`", "``")
            safe_column = column.replace("`", "``")
            cursor.execute(
                f"SELECT * FROM `{safe_table}` WHERE `{safe_column}` = %s LIMIT 200",
                (unit_id,),
            )
            rows = cursor.fetchall()
            if rows:
                details[f"{table}.{column}"] = pd.DataFrame(rows)
        cursor.close()
        return details
    finally:
        connection.close()


def delete_blood_unit_if_unreferenced(unit_id: str, hospital_id: int) -> None:
    """Delete a unit only in hera_test and only if no FK records reference it."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != SAFE_DATABASE_NAME:
            raise RuntimeError("Unit deletion blocked: database safety check failed.")
        connection.start_transaction()
        cursor.execute(
            "SELECT unit_id FROM blood_units "
            "WHERE unit_id = %s AND hospital_id = %s FOR UPDATE",
            (unit_id, hospital_id),
        )
        if not cursor.fetchone():
            raise RuntimeError("Unit not found for this hospital; nothing was deleted.")

        cursor.execute(
            "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name "
            "FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE REFERENCED_TABLE_SCHEMA = %s "
            "AND REFERENCED_TABLE_NAME = 'blood_units' "
            "AND REFERENCED_COLUMN_NAME = 'unit_id'",
            (SAFE_DATABASE_NAME,),
        )
        references = cursor.fetchall()
        dependencies = {}
        for ref in references:
            table = ref["table_name"]
            column = ref["column_name"]
            safe_table = table.replace("`", "``")
            safe_column = column.replace("`", "``")
            cursor.execute(
                f"SELECT COUNT(*) AS row_count FROM `{safe_table}` "
                f"WHERE `{safe_column}` = %s",
                (unit_id,),
            )
            count = int(cursor.fetchone()["row_count"])
            if count:
                dependencies[f"{table}.{column}"] = count
        if dependencies:
            details = ", ".join(f"{key}: {value}" for key, value in dependencies.items())
            raise RuntimeError(
                "Deletion blocked because audit or transfer records reference this unit ("
                + details + "). Preserve its history; do not delete this unit."
            )

        cursor.execute(
            "DELETE FROM blood_units WHERE unit_id = %s AND hospital_id = %s",
            (unit_id, hospital_id),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("Unit deletion failed; no matching row was removed.")
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.title("HERA Admin Panel")
st.caption("Database administration for the HERA development environment")
st.warning(
    "Development safety mode: this page is restricted to `hera_test`. "
    "It does not connect to or modify `HERA_DB`."
)

# Load database overview once
try:
    database_name, overview = load_database_overview()
except Exception as exc:
    st.error(f"Could not load database overview: {exc}")
    st.stop()

# Compute metrics
unit_rows = 0
if not overview.empty:
    unit_match = overview.loc[overview["Table"] == "blood_units", "Rows"]
    if not unit_match.empty:
        unit_rows = int(unit_match.iloc[0])

total_rows = int(overview["Rows"].sum()) if not overview.empty else 0

# ---------------------------------------------------------------------------
# Top navigation tabs
# ---------------------------------------------------------------------------
tab_overview, tab_exports, tab_hospitals, tab_inventory, tab_reset = st.tabs(
    ["📊 Overview", "📤 Exports", "🏥 Hospitals", "🩸 Blood Inventory", "♻️ Reset"]
)

# ---------------------------------------------------------------------------
# Overview tab
# ---------------------------------------------------------------------------
with tab_overview:
    st.subheader("Database Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Connected database", database_name)
    col2.metric("Tables", len(overview))
    col3.metric("Total rows", f"{total_rows:,}")

    st.write(
        "Exact row counts are queried for each table; the database remains read-only on this page."
    )
    if overview.empty:
        st.info("No base tables were found in the test database.")
    else:
        st.dataframe(overview, use_container_width=True, hide_index=True)
        st.download_button(
            "Export table counts (CSV)",
            data=overview.to_csv(index=False).encode("utf-8-sig"),
            file_name="hera_test_database_overview.csv",
            mime="text/csv",
            key="admin_export_overview",
        )

# ---------------------------------------------------------------------------
# Exports tab
# ---------------------------------------------------------------------------
with tab_exports:
    st.subheader("Export Table Data")
    st.write("Download a CSV of an individual table from `hera_test` before planning a reset.")
    if not overview.empty:
        selected_table = st.selectbox(
            "Choose a table to export",
            options=overview["Table"].tolist(),
            key="admin_export_table",
        )
        try:
            csv_bytes = export_table_csv(selected_table)
            safe_filename = "".join(
                char if char.isalnum() or char in "-_." else "_"
                for char in selected_table
            )
            st.download_button(
                f"Download {selected_table}.csv",
                data=csv_bytes,
                file_name=f"hera_test_{safe_filename}.csv",
                mime="text/csv",
                key="admin_download_selected_table",
            )
            st.toast(f"Table {selected_table} ready for download.", icon="✅")
        except Exception as exc:
            st.error(f"Export unavailable: {exc}")

# ---------------------------------------------------------------------------
# Hospitals tab
# ---------------------------------------------------------------------------
with tab_hospitals:
    st.subheader("Hospital Management")
    st.caption(
        "Search hospitals by ID or name, inspect linked records, and manage status. "
        "Deletion is allowed only when no dependent records exist."
    )

    try:
        hospitals = load_hospitals()
        if hospitals.empty:
            st.info("No hospital records found in hera_test.")
        else:
            search_text = st.text_input(
                "Search by hospital ID, name, code, or type",
                placeholder="e.g. 1, City Hospital, HOSP-001",
                key="admin_hospital_search",
            ).strip().lower()
            filtered = hospitals.copy()
            if search_text:
                searchable = (
                    filtered["hospital_id"].astype(str) + " "
                    + filtered["hospital_name"].fillna("").astype(str) + " "
                    + filtered["hospital_code"].fillna("").astype(str) + " "
                    + filtered["hospital_type"].fillna("").astype(str)
                ).str.lower()
                filtered = filtered[searchable.str.contains(search_text, regex=False)]

            display_columns = [
                "hospital_id", "hospital_code", "hospital_name", "hospital_type",
                "city", "state", "contact_number", "is_active",
            ]
            st.dataframe(filtered[display_columns], use_container_width=True, hide_index=True)

            if not filtered.empty:
                selected_id = st.selectbox(
                    "Select hospital",
                    options=filtered["hospital_id"].astype(int).tolist(),
                    format_func=lambda hid: (
                        f"ID {hid} — "
                        + str(filtered.loc[filtered["hospital_id"] == hid, "hospital_name"].iloc[0])
                    ),
                    key="admin_selected_hospital_id",
                )
                selected_row = hospitals.loc[hospitals["hospital_id"] == selected_id].iloc[0]
                selected_name = str(selected_row["hospital_name"])
                details_col, status_col = st.columns([2, 1])
                with details_col:
                    st.markdown("**Selected hospital details**")
                    st.json({
                        "hospital_id": int(selected_row["hospital_id"]),
                        "hospital_code": selected_row["hospital_code"],
                        "hospital_name": selected_name,
                        "hospital_type": selected_row["hospital_type"],
                        "city": selected_row["city"],
                        "state": selected_row["state"],
                        "contact_number": selected_row["contact_number"],
                        "is_active": bool(selected_row["is_active"]),
                    })
                with status_col:
                    st.markdown("**Hospital status**")
                    is_active_now = bool(selected_row["is_active"])
                    st.write("Active" if is_active_now else "Inactive")
                    status_label = "Deactivate hospital" if is_active_now else "Reactivate hospital"
                    if st.button(status_label, key=f"admin_toggle_hospital_{selected_id}"):
                        try:
                            set_hospital_active(int(selected_id), not is_active_now)
                            st.toast(
                                f"Hospital {selected_id} is now "
                                f"{'active' if not is_active_now else 'inactive'}.",
                                icon="✅",
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not update hospital status: {exc}")

                st.markdown("**Linked records**")
                dependencies = hospital_dependency_counts(int(selected_id))
                if dependencies:
                    st.dataframe(
                        pd.DataFrame(
                            [{"Reference": name, "Rows": count} for name, count in dependencies.items()]
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                    st.warning(
                        "This hospital has linked records. Deletion will be blocked; "
                        "deactivate it to preserve inventory and audit history."
                    )
                else:
                    st.success("No linked records were found in the checked tables. Deletion may be possible.")

                with st.expander("Delete hospital (irreversible)"):
                    st.warning(
                        "Deletion permanently removes this hospital record. It is available only "
                        "when no linked records exist and MySQL constraints permit it. "
                        "For hospitals with history, use Deactivate instead."
                    )
                    typed_name = st.text_input(
                        f"Type the exact hospital name to confirm deletion: {selected_name}",
                        key=f"admin_delete_name_{selected_id}",
                    )
                    confirm_delete = st.checkbox(
                        f"I understand this permanently deletes hospital ID {selected_id}.",
                        key=f"admin_delete_confirm_{selected_id}",
                    )
                    delete_disabled = (
                        bool(dependencies)
                        or typed_name != selected_name
                        or not confirm_delete
                    )
                    if st.button(
                        "Permanently delete hospital",
                        type="primary",
                        disabled=delete_disabled,
                        key=f"admin_delete_hospital_{selected_id}",
                    ):
                        try:
                            delete_hospital_if_unreferenced(int(selected_id), selected_name)
                            st.toast(f"Hospital {selected_id} was deleted.", icon="✅")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Hospital deletion blocked or failed: {exc}")
    except Exception as exc:
        st.error(f"Hospital management unavailable: {exc}")

# ---------------------------------------------------------------------------
# Blood Inventory tab
# ---------------------------------------------------------------------------
with tab_inventory:
    st.subheader("Hospital Blood Inventory")
    st.caption(
        "Select a hospital to inspect every blood group and unit status. "
        "Unit deletion is limited to records with no transaction or transfer history."
    )

    try:
        inventory_hospitals = load_hospitals()
        if inventory_hospitals.empty:
            st.info("No hospitals are available to inspect.")
        else:
            inventory_hospital_id = st.selectbox(
                "Choose hospital inventory",
                options=inventory_hospitals["hospital_id"].astype(int).tolist(),
                format_func=lambda hid: (
                    f"ID {hid} — "
                    + str(inventory_hospitals.loc[
                        inventory_hospitals["hospital_id"] == hid, "hospital_name"
                    ].iloc[0])
                ),
                key="admin_inventory_hospital_id",
            )
            inventory_hospital = inventory_hospitals.loc[
                inventory_hospitals["hospital_id"] == inventory_hospital_id
            ].iloc[0]
            st.markdown(
                f"**{inventory_hospital['hospital_name']}** · "
                f"Hospital ID `{inventory_hospital_id}` · "
                f"{inventory_hospital['city'] or 'City not set'}, "
                f"{inventory_hospital['state'] or 'State not set'}"
            )

            units = load_hospital_inventory(int(inventory_hospital_id))
            if units.empty:
                st.info("This hospital currently has no blood-unit records.")
            else:
                # Sub-navigation for blood inventory
                inv_sub = st.radio(
                    "Inventory view",
                    ["Summary", "Unit List", "Manage Units"],
                    horizontal=True,
                    key="admin_inventory_sub_nav",
                    label_visibility="collapsed",
                )
                groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

                if inv_sub == "Summary":
                    normalized_status = units["status"].fillna("").astype(str).str.upper()
                    available_count = int((normalized_status == "AVAILABLE").sum())
                    reserved_count = int((normalized_status == "RESERVED").sum())
                    transfused_count = int((normalized_status == "TRANSFUSED").sum())
                    other_count = int(
                        len(units) - available_count - reserved_count - transfused_count
                    )
                    m1, m2, m3, m4, m5 = st.columns(5)
                    m1.metric("Total units", len(units))
                    m2.metric("Available", available_count)
                    m3.metric("Reserved", reserved_count)
                    m4.metric("Transfused", transfused_count)
                    m5.metric("Other statuses", other_count)

                    st.markdown("**Blood group summary**")
                    summary_rows = []
                    for group in groups:
                        group_units = units[
                            units["blood_group"].astype(str).str.upper() == group
                        ]
                        group_status = group_units["status"].fillna("").astype(str).str.upper()
                        summary_rows.append({
                            "Blood group": group,
                            "Total": int(len(group_units)),
                            "Available": int((group_status == "AVAILABLE").sum()),
                            "Reserved": int((group_status == "RESERVED").sum()),
                            "Transfused": int((group_status == "TRANSFUSED").sum()),
                            "Other": int(
                                len(group_units)
                                - (group_status.isin(["AVAILABLE", "RESERVED", "TRANSFUSED"])).sum()
                            ),
                        })
                    st.dataframe(
                        pd.DataFrame(summary_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

                elif inv_sub == "Unit List":
                    status_options = ["All"] + sorted(
                        units["status"].fillna("UNKNOWN").astype(str).unique().tolist()
                    )
                    filter_col, group_col = st.columns(2)
                    with filter_col:
                        chosen_status = st.selectbox(
                            "Filter by status",
                            status_options,
                            key="admin_unit_status_filter",
                        )
                    with group_col:
                        chosen_group = st.selectbox(
                            "Filter by blood group",
                            ["All"] + groups,
                            key="admin_unit_group_filter",
                        )
                    visible_units = units.copy()
                    if chosen_status != "All":
                        visible_units = visible_units[
                            visible_units["status"].fillna("UNKNOWN").astype(str)
                            == chosen_status
                        ]
                    if chosen_group != "All":
                        visible_units = visible_units[
                            visible_units["blood_group"].astype(str).str.upper()
                            == chosen_group
                        ]
                    table_columns = [
                        "unit_id", "blood_group", "status", "collection_date",
                        "expiry_date", "fridge_id", "shelf_id", "slot_number", "donor_id",
                    ]
                    st.dataframe(
                        visible_units[table_columns],
                        use_container_width=True,
                        hide_index=True,
                    )
                    st.download_button(
                        "Export this hospital's inventory (CSV)",
                        data=units.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"hera_test_hospital_{int(inventory_hospital_id)}_blood_inventory.csv",
                        mime="text/csv",
                        key="admin_export_hospital_inventory",
                    )
                    st.toast("Inventory CSV ready for download.", icon="✅")

                elif inv_sub == "Manage Units":
                    st.markdown("**Delete an individual blood-unit record**")
                    st.warning(
                        "Deletion is permanent and is blocked if any transaction, transfer, "
                        "or other foreign-key record references the unit. Transfused and "
                        "historical units should normally be retained for auditability."
                    )

                    # Determine which units are visible based on prior filters (reuse from Unit List? We'll just show all)
                    deletable_candidates = units["unit_id"].astype(str).tolist()
                    if not deletable_candidates:
                        st.info("No units match the current filters.")
                    else:
                        selected_unit_id = st.selectbox(
                            "Choose unit to inspect for deletion",
                            options=deletable_candidates,
                            key="admin_selected_unit_delete",
                        )
                        try:
                            unit_dependencies = blood_unit_dependencies(str(selected_unit_id))
                            if unit_dependencies:
                                st.error(
                                    "Linked records found. Inspect the actual records below before deciding what to do."
                                )
                                st.dataframe(
                                    pd.DataFrame([
                                        {"Linked table and column": key, "Matching rows": value}
                                        for key, value in unit_dependencies.items()
                                    ]),
                                    use_container_width=True,
                                    hide_index=True,
                                )
                                with st.expander("Inspect linked record details", expanded=True):
                                    st.caption(
                                        "These are the actual rows referencing this blood unit. "
                                        "Audit transactions and transfer history should normally be retained; "
                                        "this inspector is read-only and will not remove history."
                                    )
                                    linked_details = load_blood_unit_dependency_details(
                                        str(selected_unit_id)
                                    )
                                    for linked_table, linked_rows in linked_details.items():
                                        st.markdown(
                                            f"**{linked_table}** · {len(linked_rows)} matching row(s)"
                                        )
                                        st.dataframe(
                                            linked_rows,
                                            use_container_width=True,
                                            hide_index=True,
                                        )
                                        st.download_button(
                                            f"Export {linked_table} linked records (CSV)",
                                            data=linked_rows.to_csv(index=False).encode("utf-8-sig"),
                                            file_name=(
                                                f"hera_test_{str(selected_unit_id).replace('/', '_')}_"
                                                f"{linked_table.replace('.', '_')}_linked_records.csv"
                                            ),
                                            mime="text/csv",
                                            key=f"admin_export_linked_{str(selected_unit_id)}_{linked_table}",
                                        )
                                st.warning(
                                    "Physical deletion is disabled while linked records exist. "
                                    "Do not delete audit or transfer history just to make this button available. "
                                    "If a linked row is genuinely erroneous, review and correct it through a "
                                    "separate, explicitly scoped workflow that preserves auditability."
                                )
                            else:
                                st.success(
                                    "No foreign-key references were found for this unit. Deletion may be possible."
                                )
                            unit_confirmation = st.text_input(
                                f"Type the exact unit ID to confirm deletion: {selected_unit_id}",
                                key=f"admin_delete_unit_confirmation_{selected_unit_id}",
                            )
                            unit_checkbox = st.checkbox(
                                f"I understand this permanently deletes unit {selected_unit_id}.",
                                key=f"admin_delete_unit_checkbox_{selected_unit_id}",
                            )
                            if st.button(
                                "Delete selected blood unit",
                                type="primary",
                                disabled=bool(unit_dependencies)
                                or unit_confirmation != str(selected_unit_id)
                                or not unit_checkbox,
                                key=f"admin_delete_unit_button_{selected_unit_id}",
                            ):
                                delete_blood_unit_if_unreferenced(
                                    str(selected_unit_id), int(inventory_hospital_id)
                                )
                                st.toast(
                                    f"Blood unit {selected_unit_id} was deleted from hera_test.",
                                    icon="✅",
                                )
                                st.rerun()
                        except Exception as exc:
                            st.error(f"Could not inspect/delete this blood unit: {exc}")
    except Exception as exc:
        st.error(f"Hospital inventory unavailable: {exc}")

# ---------------------------------------------------------------------------
# Reset tab
# ---------------------------------------------------------------------------
with tab_reset:
    st.subheader("Database Reset")
    st.info(
        "Reset controls are not enabled yet. Before adding a destructive action, "
        "confirm whether you want to clear only development/test records or reset "
        "all operational records in `hera_test`. The reset will preserve the schema; "
        "forecasting tables and reference tables should be handled explicitly."
    )
    st.caption(
        "Hospital status changes and hospital-specific inventory management are supported in hera_test. "
        "Blood-unit deletion is blocked when dependent records exist. Database-wide reset remains disabled."
    )