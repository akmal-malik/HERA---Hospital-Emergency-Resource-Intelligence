"""
HERA ◆ Synthetic Blood Bank Historical Data Generator

Generates research-informed synthetic daily blood-bank
operations for five fictional hospitals and eight blood groups.

This data is synthetic and must not be interpreted as
real hospital or clinical data.
"""

import math
import random
from datetime import timedelta
from pathlib import Path

import pandas as pd

from python.utils.config import (
    BASE_DAILY_DEMAND,
    BLOOD_GROUP_FACTORS,
    END_DATE,
    HOSPITAL_PROFILES,
    INITIAL_COVERAGE_DAYS,
    LEAD_TIME_DAYS,
    RANDOM_SEED,
    SEASONAL_AMPLITUDE,
    START_DATE,
    TRANSFER_PROBABILITY,
    TRANSFER_LOW_STOCK_THRESHOLD,
    TRANSFER_SURPLUS_THRESHOLD,
    MIN_TRANSFER_QUANTITY,
    MAX_TRANSFER_QUANTITY,
    WEEKLY_FACTORS,
    SYNTHETIC_OUTPUT_FILE,
)


# ============================================================
# RANDOMNESS
# ============================================================

random.seed(RANDOM_SEED)


# ============================================================
# DEMAND FUNCTIONS
# ============================================================

def get_seasonal_factor(current_date):
    """
    Returns an illustrative annual seasonal factor.
    """

    day_of_year = current_date.timetuple().tm_yday

    return (
        1
        + SEASONAL_AMPLITUDE
        * math.sin(2 * math.pi * day_of_year / 365)
    )


def calculate_expected_demand(
    hospital_id,
    blood_group,
    current_date
):
    """
    Calculates expected daily demand before random variation.
    """

    hospital = HOSPITAL_PROFILES[hospital_id]

    hospital_factor = hospital["demand_multiplier"]
    blood_group_factor = BLOOD_GROUP_FACTORS[blood_group]

    weekday_factor = WEEKLY_FACTORS[
        current_date.weekday()
    ]

    seasonal_factor = get_seasonal_factor(
        current_date
    )

    expected_demand = (
        BASE_DAILY_DEMAND
        * hospital_factor
        * blood_group_factor
        * weekday_factor
        * seasonal_factor
    )

    return max(expected_demand, 0.1)


def generate_regular_demand(expected_demand):
    """
    Generates integer demand using a Poisson-like process.

    Python's standard random module does not provide Poisson,
    so we use a simple Knuth implementation.
    """

    threshold = math.exp(-expected_demand)

    product = 1.0
    count = 0

    while product > threshold:
        count += 1
        product *= random.random()

    return count - 1


# ============================================================
# EMERGENCY DEMAND
# ============================================================

def generate_emergency_demand(
    hospital_id,
    total_regular_demand
):
    """
    Generates occasional emergency demand.
    """

    hospital = HOSPITAL_PROFILES[hospital_id]

    event_probability = hospital[
        "emergency_probability"
    ]

    emergency_event = (
        random.random() < event_probability
    )

    if not emergency_event:
        return 0

    if total_regular_demand == 0:
        base_spike = random.randint(2, 5)
    else:
        base_spike = random.randint(2, 10)

    return base_spike


# ============================================================
# INITIAL INVENTORY
# ============================================================

def calculate_initial_stock(
    hospital_id,
    blood_group
):
    """
    Calculates the initial inventory using
    expected daily demand × coverage days.
    """

    expected_daily_demand = calculate_expected_demand(
        hospital_id,
        blood_group,
        START_DATE
    )

    initial_stock = math.ceil(
        expected_daily_demand
        * INITIAL_COVERAGE_DAYS
    )

    return max(initial_stock, 1)


# ============================================================
# REPLENISHMENT
# ============================================================

def calculate_replenishment(
    opening_stock,
    expected_demand
):
    """
    Determines whether additional blood should be received.

    This is a simplified simulation rule.
    """

    reorder_point = math.ceil(
        expected_demand * LEAD_TIME_DAYS
    )

    target_stock = math.ceil(
        expected_demand * INITIAL_COVERAGE_DAYS
    )

    if opening_stock <= reorder_point:
        replenishment = max(
            target_stock - opening_stock,
            0
        )

        return replenishment

    # Small probability of routine replenishment
    if random.random() < 0.10:
        return random.randint(1, 4)

    return 0


# ============================================================
# EXPIRY
# ============================================================

def calculate_expiry(
    opening_stock,
    units_received,
    units_transferred_in,
    units_transfused
):
    """
    Simulates a small amount of expiry when inventory
    is sufficiently high relative to daily consumption.

    This is an aggregate approximation.
    """

    available_before_expiry = (
        opening_stock
        + units_received
        + units_transferred_in
    )

    if available_before_expiry <= 0:
        return 0

    if units_transfused <= 0:
        utilization_ratio = 0
    else:
        utilization_ratio = (
            units_transfused
            / available_before_expiry
        )

    # Higher unused inventory → greater expiry probability.
    excess_inventory = (
        available_before_expiry
        * (1 - utilization_ratio)
    )

    if excess_inventory <= 5:
        return 0

    expiry_probability = min(
        0.20,
        0.01 + (excess_inventory / 100)
    )

    if random.random() < expiry_probability:
        maximum_expiry = max(
            1,
            int(excess_inventory * 0.10)
        )

        return random.randint(
            1,
            maximum_expiry
        )

    return 0


# ============================================================
# TRANSFERS
# ============================================================


def generate_transfer_candidates(inventory_state):
    """
    Allocate same-blood-group transfers from surplus hospitals
    to shortage hospitals.

    Recipients are prioritized by lowest stock first. Donors are
    prioritized by highest stock first. Each donor's available
    stock is reduced as transfers are allocated, preventing
    repeated allocation of the same inventory.

    Returns:
        transfers_in:  {(hospital_id, blood_group): units}
        transfers_out: {(hospital_id, blood_group): units}
    """

    transfers_in = {}
    transfers_out = {}

    for blood_group in BLOOD_GROUP_FACTORS:
        donors = []
        recipients = []

        for hospital_id in HOSPITAL_PROFILES:
            key = (hospital_id, blood_group)
            stock = inventory_state.get(key, 0)

            if stock >= TRANSFER_SURPLUS_THRESHOLD:
                transferable = stock - TRANSFER_SURPLUS_THRESHOLD

                if transferable >= MIN_TRANSFER_QUANTITY:
                    donors.append({
                        "hospital_id": hospital_id,
                        "stock": stock,
                        "remaining_surplus": transferable,
                    })

            elif stock <= TRANSFER_LOW_STOCK_THRESHOLD:
                recipients.append({
                    "hospital_id": hospital_id,
                    "stock": stock,
                    "remaining_need": (
                        TRANSFER_LOW_STOCK_THRESHOLD + 1 - stock
                    ),
                })

        # Most urgent recipient first; break ties by hospital ID.
        recipients.sort(
            key=lambda item: (
                item["stock"],
                item["hospital_id"],
            )
        )

        # Highest stock donor first; break ties by hospital ID.
        donors.sort(
            key=lambda item: (
                -item["stock"],
                item["hospital_id"],
            )
        )

        for recipient in recipients:
            for donor in donors:
                if recipient["remaining_need"] <= 0:
                    break

                if donor["remaining_surplus"] < MIN_TRANSFER_QUANTITY:
                    continue

                quantity = min(
                    MAX_TRANSFER_QUANTITY,
                    donor["remaining_surplus"],
                    recipient["remaining_need"],
                )

                if quantity < MIN_TRANSFER_QUANTITY:
                    continue

                donor_key = (donor["hospital_id"], blood_group)
                recipient_key = (
                    recipient["hospital_id"],
                    blood_group,
                )

                transfers_out[donor_key] = (
                    transfers_out.get(donor_key, 0) + quantity
                )
                transfers_in[recipient_key] = (
                    transfers_in.get(recipient_key, 0) + quantity
                )

                donor["remaining_surplus"] -= quantity
                recipient["remaining_need"] -= quantity

    return transfers_in, transfers_out


# ============================================================
# DATASET GENERATION
# ============================================================

def generate_dataset():

    inventory = {}

    records = []

    current_date = START_DATE

    # --------------------------------------------------------
    # Initialize inventory
    # --------------------------------------------------------

    for hospital_id in HOSPITAL_PROFILES:

        for blood_group in BLOOD_GROUP_FACTORS:

            inventory[
                (hospital_id, blood_group)
            ] = calculate_initial_stock(
                hospital_id,
                blood_group
            )

    # --------------------------------------------------------
    # Generate daily records
    # --------------------------------------------------------

    while current_date <= END_DATE:

        # ----------------------------------------------------
        # Step 1: Generate historical transfers
        # ----------------------------------------------------

        transfers_in, transfers_out = (
            generate_transfer_candidates(
                inventory
            )
        )

        # ----------------------------------------------------
        # Step 2: Generate each hospital/group record
        # ----------------------------------------------------

        daily_closing_inventory = {}

        for hospital_id in HOSPITAL_PROFILES:

            hospital_type = HOSPITAL_PROFILES[
                hospital_id
            ]["hospital_type"]

            for blood_group in BLOOD_GROUP_FACTORS:

                key = (
                    hospital_id,
                    blood_group
                )

                opening_stock = inventory[key]

                expected_demand = calculate_expected_demand(
                    hospital_id,
                    blood_group,
                    current_date
                )

                regular_demand = generate_regular_demand(
                    expected_demand
                )

                emergency_requests = (
                    generate_emergency_demand(
                        hospital_id,
                        regular_demand
                    )
                )

                units_requested = (
                    regular_demand
                    + emergency_requests
                )

                units_transferred_in = transfers_in.get(
                    key,
                    0
                )

                units_transferred_out = transfers_out.get(
                    key,
                    0
                )

                units_received = calculate_replenishment(
                    opening_stock,
                    expected_demand
                )

                available_supply = (
                    opening_stock
                    + units_received
                    + units_transferred_in
                    - units_transferred_out
                )

                available_supply = max(
                    available_supply,
                    0
                )

                units_transfused = min(
                    units_requested,
                    available_supply
                )

                units_expired = calculate_expiry(
                    opening_stock,
                    units_received,
                    units_transferred_in,
                    units_transfused
                )

                units_expired = min(
                    units_expired,
                    max(
                        available_supply
                        - units_transfused,
                        0
                    )
                )

                closing_stock = (
                    opening_stock
                    + units_received
                    + units_transferred_in
                    - units_transfused
                    - units_expired
                    - units_transferred_out
                )

                closing_stock = max(
                    closing_stock,
                    0
                )

                unfulfilled_demand = (
                    units_requested
                    - units_transfused
                )

                records.append({
                    "date": current_date.isoformat(),
                    "hospital_id": hospital_id,
                    "hospital_type": hospital_type,
                    "blood_group": blood_group,
                    "opening_stock": opening_stock,
                    "units_received": units_received,
                    "units_requested": units_requested,
                    "units_transfused": units_transfused,
                    "unfulfilled_demand": unfulfilled_demand,
                    "emergency_requests": emergency_requests,
                    "units_expired": units_expired,
                    "units_transferred_in": units_transferred_in,
                    "units_transferred_out": units_transferred_out,
                    "closing_stock": closing_stock,
                })

                daily_closing_inventory[key] = (
                    closing_stock
                )

        inventory = daily_closing_inventory

        current_date += timedelta(days=1)

    return pd.DataFrame(records)


# ============================================================
# SAVE DATASET
# ============================================================

def save_dataset(df):

    output_path = Path(
        SYNTHETIC_OUTPUT_FILE
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        output_path,
        index=False
    )

    print()
    print("=" * 60)
    print("HERA SYNTHETIC DATA GENERATION COMPLETE")
    print("=" * 60)

    print(f"Rows generated : {len(df):,}")
    print(f"Columns        : {len(df.columns)}")
    print(f"Output         : {output_path}")
    print(
        f"Date range     : "
        f"{df['date'].min()} → {df['date'].max()}"
    )

    print()
    print("Hospitals:")
    print(df["hospital_id"].nunique())

    print()
    print("Blood groups:")
    print(df["blood_group"].nunique())

    print()
    print("Expected rows:")
    print(
        len(HOSPITAL_PROFILES)
        * len(BLOOD_GROUP_FACTORS)
        * (
            END_DATE - START_DATE
        ).days
        + len(HOSPITAL_PROFILES)
        * len(BLOOD_GROUP_FACTORS)
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    dataset = generate_dataset()

    save_dataset(dataset)