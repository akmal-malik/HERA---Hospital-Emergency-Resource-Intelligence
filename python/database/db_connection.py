import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv


# Resolve the HERA project root from this file's location.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / "config" / ".env"

# Load existing credentials without overriding environment variables.
load_dotenv(dotenv_path=ENV_PATH)


def get_db_connection():
    """Create and return a connection to the HERA MySQL database."""

    required_vars = [
        "HERA_DB_HOST",
        "HERA_DB_PORT",
        "HERA_DB_USER",
        "HERA_DB_PASSWORD",
        "HERA_DB_NAME",
    ]

    missing = [
        key for key in required_vars
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            "Missing database configuration: "
            + ", ".join(missing)
            + f". Check {ENV_PATH}"
        )

    return mysql.connector.connect(
        host=os.environ["HERA_DB_HOST"],
        port=int(os.getenv("HERA_DB_PYTHON_PORT", "3306")),
        user=os.environ["HERA_DB_USER"],
        password=os.environ["HERA_DB_PASSWORD"],
        database=os.environ["HERA_DB_NAME"],
        connection_timeout=5,
    )


def get_test_db_connection():
    """Connect only to the isolated hera_test database."""
    required_vars = [
        "HERA_DB_HOST",
        "HERA_DB_USER",
        "HERA_DB_PASSWORD",
    ]

    missing = [key for key in required_vars if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing test database configuration: "
            + ", ".join(missing)
        )

    return mysql.connector.connect(
        host=os.environ["HERA_DB_HOST"],
        port=int(os.getenv("HERA_DB_PYTHON_PORT", "3306")),
        user=os.environ["HERA_DB_USER"],
        password=os.environ["HERA_DB_PASSWORD"],
        database="hera_test",
        connection_timeout=5,
    )



def load_live_inventory():
    """Load current blood-unit records from MySQL without modifying data."""
    import pandas as pd

    query = """
        SELECT
            bu.unit_id,
            bu.hospital_id,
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
        LEFT JOIN hospitals AS h
            ON h.hospital_id = bu.hospital_id
        ORDER BY
            bu.expiry_date ASC,
            bu.hospital_id,
            bu.blood_group
    """

    connection = get_db_connection()

    try:
        return pd.read_sql(query, connection)
    finally:
        connection.close()
