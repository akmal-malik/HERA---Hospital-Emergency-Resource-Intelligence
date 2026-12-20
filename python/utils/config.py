"""
HERA ◆ Synthetic Blood Bank Data Configuration

All values in this file are simulation parameters.
They are not clinical recommendations or real hospital statistics.
"""

from datetime import date


# ============================================================
# DATASET CONFIGURATION
# ============================================================

RANDOM_SEED = 42

START_DATE = date(2025, 1, 1)
END_DATE = date(2025, 12, 31)

EXPECTED_DAYS = (END_DATE - START_DATE).days + 1

EXPECTED_HOSPITALS = 5
EXPECTED_BLOOD_GROUPS = 8

EXPECTED_RECORDS = (
    EXPECTED_DAYS
    * EXPECTED_HOSPITALS
    * EXPECTED_BLOOD_GROUPS
)


# ============================================================
# HOSPITAL PROFILES
# ============================================================

HOSPITAL_PROFILES = {
    1: {
        "hospital_code": "HERA-H001",
        "hospital_type": "TERTIARY",
        "demand_multiplier": 1.40,
        "emergency_probability": 0.06,
    },

    2: {
        "hospital_code": "HERA-H002",
        "hospital_type": "GENERAL",
        "demand_multiplier": 1.10,
        "emergency_probability": 0.04,
    },

    3: {
        "hospital_code": "HERA-H003",
        "hospital_type": "TRAUMA",
        "demand_multiplier": 1.30,
        "emergency_probability": 0.12,
    },

    4: {
        "hospital_code": "HERA-H004",
        "hospital_type": "MATERNITY",
        "demand_multiplier": 1.00,
        "emergency_probability": 0.07,
    },

    5: {
        "hospital_code": "HERA-H005",
        "hospital_type": "COMMUNITY",
        "demand_multiplier": 0.60,
        "emergency_probability": 0.02,
    },
}


# ============================================================
# BLOOD GROUP CONFIGURATION
# ============================================================

BLOOD_GROUP_FACTORS = {
    "O+": 1.25,
    "A+": 1.15,
    "B+": 1.00,
    "AB+": 0.55,
    "O-": 0.35,
    "A-": 0.30,
    "B-": 0.25,
    "AB-": 0.15,
}


# ============================================================
# DEMAND MODEL
# ============================================================

BASE_DAILY_DEMAND = 6


# ============================================================
# DAY-OF-WEEK FACTORS
# ============================================================

WEEKLY_FACTORS = {
    0: 1.08,  # Monday
    1: 1.05,  # Tuesday
    2: 1.03,  # Wednesday
    3: 1.02,  # Thursday
    4: 1.08,  # Friday
    5: 0.92,  # Saturday
    6: 0.85,  # Sunday
}


# ============================================================
# SEASONALITY
# ============================================================

SEASONAL_AMPLITUDE = 0.10


# ============================================================
# INVENTORY
# ============================================================

INITIAL_COVERAGE_DAYS = 7

LEAD_TIME_DAYS = 2

MINIMUM_REORDER_QUANTITY = 2


# ============================================================
# EMERGENCY DEMAND
# ============================================================

EMERGENCY_MIN_SPIKE = 2
EMERGENCY_MAX_SPIKE = 10


# ============================================================
# EXPIRY
# ============================================================

BASE_EXPIRY_RATE = 0.01

HIGH_STOCK_EXPIRY_THRESHOLD = 1.5


# ============================================================
# INTER-HOSPITAL TRANSFERS
# ============================================================

TRANSFER_PROBABILITY = 0.03

MIN_TRANSFER_QUANTITY = 1
MAX_TRANSFER_QUANTITY = 5

TRANSFER_LOW_STOCK_THRESHOLD = 3

TRANSFER_SURPLUS_THRESHOLD = 20


# ============================================================
# OUTPUT FILES
# ============================================================

SYNTHETIC_OUTPUT_FILE = (
    "data/synthetic/blood_bank_history_2025.csv"
)

PROCESSED_OUTPUT_FILE = (
    "data/processed/blood_bank_history_2025_processed.csv"
)


# ============================================================
# VALIDATION
# ============================================================

VALID_BLOOD_GROUPS = tuple(BLOOD_GROUP_FACTORS.keys())

VALID_HOSPITAL_IDS = tuple(HOSPITAL_PROFILES.keys())