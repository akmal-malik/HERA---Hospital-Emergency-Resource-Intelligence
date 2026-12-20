"""
HERA ◆ Controlled Transfer Policy Experiment

Compares:
1. A newly defined 3% probabilistic reference policy.
2. The current shortage-prioritized transfer policy.

This is a synthetic simulation, not clinical validation.
The probabilistic reference is NOT claimed to reproduce the
missing historical transfer algorithm.

Run from the HERA project root:
python python/analysis/compare_transfer_policies.py
"""


import math
import random
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd


from python.data.generate_dataset import (
    calculate_expected_demand,
    calculate_initial_stock,
    generate_transfer_candidates,
)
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
    TRANSFER_LOW_STOCK_THRESHOLD,
    TRANSFER_PROBABILITY,
    TRANSFER_SURPLUS_THRESHOLD,
    MIN_TRANSFER_QUANTITY,
    MAX_TRANSFER_QUANTITY,
    WEEKLY_FACTORS,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "transfer_policy_experiment"
DOCS_DIR = PROJECT_ROOT / "docs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

BLOOD_GROUPS = list(BLOOD_GROUP_FACTORS)
HOSPITAL_IDS = list(HOSPITAL_PROFILES)

# Independent, repeatable random streams by simulation event.
STREAMS = {
    "regular": 11,
    "emergency": 23,
    "replenishment": 37,
    "expiry": 41,
    "transfer": 53,
}


def cell_rng(current_date, hospital_id, blood_group, stream):
    """Create a reproducible RNG independent of other event streams."""
    day_number = current_date.toordinal()
    group_number = BLOOD_GROUPS.index(blood_group) + 1

    seed = (
        RANDOM_SEED * 1_000_000_000
        + day_number * 10_000
        + hospital_id * 100
        + group_number
        + STREAMS[stream] * 10_000_000_000
    )
    return random.Random(seed)


def poisson_like_demand(expected_demand, rng):
    """Match the generator's Knuth Poisson-like demand process."""
    threshold = math.exp(-expected_demand)
    product = 1.0
    count = 0

    while product > threshold:
        count += 1
        product *= rng.random()

    return count - 1


def emergency_demand(hospital_id, regular_demand, rng):
    """Match the generator's emergency event logic."""
    probability = HOSPITAL_PROFILES[hospital_id][
        "emergency_probability"
    ]

    if rng.random() >= probability:
        return 0

    if regular_demand == 0:
        return rng.randint(2, 5)

    return rng.randint(2, 10)


def replenishment(opening_stock, expected_demand, rng):
    """Match the current generator's replenishment rule."""
    reorder_point = math.ceil(expected_demand * LEAD_TIME_DAYS)
    target_stock = math.ceil(
        expected_demand * INITIAL_COVERAGE_DAYS
    )

    if opening_stock <= reorder_point:
        return max(target_stock - opening_stock, 0)

    if rng.random() < 0.10:
        return rng.randint(1, 4)

    return 0


def expiry(opening_stock, units_received, units_transferred_in,
           units_transfused, rng):
    """Match the existing aggregate expiry approximation."""
    available = (
        opening_stock + units_received + units_transferred_in
    )

    if available <= 0:
        return 0

    utilization = (
        units_transfused / available if units_transfused > 0 else 0
    )
    excess = available * (1 - utilization)

    if excess <= 5:
        return 0

    probability = min(0.20, 0.01 + excess / 100)

    if rng.random() < probability:
        maximum = max(1, int(excess * 0.10))
        return rng.randint(1, maximum)

    return 0


def probabilistic_reference_transfers(inventory_state, current_date):
    """
    Newly defined reference policy:
    For each blood group, there is a 3% chance per day of initiating
    at most one transfer, provided an eligible donor and recipient
    exist. Donors retain the configured surplus threshold.
    """
    transfers_in = {}
    transfers_out = {}

    for group_index, blood_group in enumerate(BLOOD_GROUPS):
        rng = cell_rng(
            current_date,
            0,
            blood_group,
            "transfer",
        )

        if rng.random() >= TRANSFER_PROBABILITY:
            continue

        donors = [
            hospital_id
            for hospital_id in HOSPITAL_IDS
            if inventory_state[(hospital_id, blood_group)]
            >= TRANSFER_SURPLUS_THRESHOLD + MIN_TRANSFER_QUANTITY
        ]
        recipients = [
            hospital_id
            for hospital_id in HOSPITAL_IDS
            if inventory_state[(hospital_id, blood_group)]
            <= TRANSFER_LOW_STOCK_THRESHOLD
        ]

        if not donors or not recipients:
            continue

        donor_id = rng.choice(donors)
        recipient_id = rng.choice(recipients)

        donor_stock = inventory_state[(donor_id, blood_group)]
        recipient_stock = inventory_state[(recipient_id, blood_group)]

        donor_surplus = donor_stock - TRANSFER_SURPLUS_THRESHOLD
        recipient_need = TRANSFER_LOW_STOCK_THRESHOLD + 1 - recipient_stock

        quantity = min(
            rng.randint(MIN_TRANSFER_QUANTITY, MAX_TRANSFER_QUANTITY),
            donor_surplus,
            recipient_need,
        )

        if quantity < MIN_TRANSFER_QUANTITY:
            continue

        transfers_out[(donor_id, blood_group)] = quantity
        transfers_in[(recipient_id, blood_group)] = quantity

    return transfers_in, transfers_out


def simulate(policy_name):
    """Simulate one policy using identical event-specific random streams."""
    inventory = {
        (hospital_id, blood_group): calculate_initial_stock(
            hospital_id, blood_group
        )
        for hospital_id in HOSPITAL_IDS
        for blood_group in BLOOD_GROUPS
    }

    records = []
    current_date = START_DATE

    while current_date <= END_DATE:
        if policy_name == "probabilistic_reference":
            transfers_in, transfers_out = (
                probabilistic_reference_transfers(
                    inventory, current_date
                )
            )
        elif policy_name == "shortage_prioritized":
            transfers_in, transfers_out = (
                generate_transfer_candidates(inventory)
            )
        else:
            raise ValueError(f"Unknown policy: {policy_name}")

        daily_closing_inventory = {}

        for hospital_id in HOSPITAL_IDS:
            hospital_type = HOSPITAL_PROFILES[hospital_id][
                "hospital_type"
            ]

            for blood_group in BLOOD_GROUPS:
                key = (hospital_id, blood_group)
                opening_stock = inventory[key]

                expected_demand = calculate_expected_demand(
                    hospital_id, blood_group, current_date
                )

                regular = poisson_like_demand(
                    expected_demand,
                    cell_rng(current_date, hospital_id,
                             blood_group, "regular"),
                )
                emergency = emergency_demand(
                    hospital_id,
                    regular,
                    cell_rng(current_date, hospital_id,
                             blood_group, "emergency"),
                )
                requested = regular + emergency

                received = replenishment(
                    opening_stock,
                    expected_demand,
                    cell_rng(current_date, hospital_id,
                             blood_group, "replenishment"),
                )

                transfer_in = transfers_in.get(key, 0)
                transfer_out = transfers_out.get(key, 0)

                available = max(
                    opening_stock + received + transfer_in
                    - transfer_out,
                    0,
                )

                transfused = min(requested, available)

                expired = expiry(
                    opening_stock,
                    received,
                    transfer_in,
                    transfused,
                    cell_rng(current_date, hospital_id,
                             blood_group, "expiry"),
                )
                expired = min(
                    expired,
                    max(available - transfused, 0),
                )

                closing = max(
                    opening_stock + received + transfer_in
                    - transfused - expired - transfer_out,
                    0,
                )

                unfulfilled = requested - transfused

                records.append({
                    "date": current_date.isoformat(),
                    "hospital_id": hospital_id,
                    "hospital_type": hospital_type,
                    "blood_group": blood_group,
                    "opening_stock": opening_stock,
                    "units_received": received,
                    "units_requested": requested,
                    "units_transfused": transfused,
                    "unfulfilled_demand": unfulfilled,
                    "emergency_requests": emergency,
                    "units_expired": expired,
                    "units_transferred_in": transfer_in,
                    "units_transferred_out": transfer_out,
                    "closing_stock": closing,
                })

                daily_closing_inventory[key] = closing

        inventory = daily_closing_inventory
        current_date += pd.Timedelta(days=1)

    return pd.DataFrame(records)


def validate_results(df, policy_name):
    """Check inventory accounting and transfer conservation."""
    balance = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
        - df["units_transfused"]
        - df["units_expired"]
        - df["units_transferred_out"]
    )

    assert len(df) == 14600, f"{policy_name}: unexpected row count"
    assert not df.duplicated(
        ["date", "hospital_id", "blood_group"]
    ).any(), f"{policy_name}: duplicate records"
    assert (df["units_requested"] >= df["units_transfused"]).all()
    assert (
        df["unfulfilled_demand"]
        == df["units_requested"] - df["units_transfused"]
    ).all()
    assert (df["closing_stock"] == balance).all(), (
        f"{policy_name}: inventory balance failure"
    )
    assert (df["closing_stock"] >= 0).all()
    assert (
        df["units_transferred_in"].sum()
        == df["units_transferred_out"].sum()
    ), f"{policy_name}: transfer conservation failure"


def summarize(df, policy_name):
    requested = int(df["units_requested"].sum())
    transfused = int(df["units_transfused"].sum())
    unfulfilled = int(df["unfulfilled_demand"].sum())
    expired = int(df["units_expired"].sum())
    transfer_in = int(df["units_transferred_in"].sum())
    transfer_out = int(df["units_transferred_out"].sum())

    return {
        "policy": policy_name,
        "records": len(df),
        "requested": requested,
        "transfused": transfused,
        "unfulfilled_demand": unfulfilled,
        "fulfillment_rate_pct": (
            100 * transfused / requested if requested else 0
        ),
        "expired_units": expired,
        "transfer_in": transfer_in,
        "transfer_out": transfer_out,
        "stockout_records": int(
            (df["unfulfilled_demand"] > 0).sum()
        ),
        "ending_inventory": int(df["closing_stock"].sum()),
    }


def main():
    policies = {
        "probabilistic_reference": "probabilistic_reference.csv",
        "shortage_prioritized": "shortage_prioritized.csv",
    }

    summaries = []

    for policy, filename in policies.items():
        print(f"Simulating: {policy}")
        df = simulate(policy)
        validate_results(df, policy)

        output_path = OUTPUT_DIR / filename
        df.to_csv(output_path, index=False)

        summary = summarize(df, policy)
        summaries.append(summary)

        print(f"  Validation passed: {len(df):,} records")
        print(f"  Saved: {output_path}")

    summary_df = pd.DataFrame(summaries)
    summary_path = OUTPUT_DIR / "policy_summary.csv"
    summary_df.to_csv(summary_path, index=False)

    reference = summary_df.iloc[0]
    proposed = summary_df.iloc[1]

    report = [
        "# HERA Transfer Policy Experiment",
        "",
        "## Purpose",
        "",
        "Compare two transfer rules under controlled synthetic inputs.",
        "This is a simulation experiment, not clinical validation.",
        "",
        "## Policies",
        "",
        "- **Probabilistic reference:** newly defined 3% daily chance "
        "per blood group of one transfer when eligible donor/recipient "
        "pairs exist. This is not a recovered historical algorithm.",
        "- **Shortage-prioritized:** the current stock-threshold policy "
        "that prioritizes low-stock recipients and high-stock donors.",
        "",
        "## Results",
        "",
        summary_df.to_markdown(index=False),
        "",
        "## Difference: shortage-prioritized minus reference",
        "",
    ]

    metrics = [
        ("Unfulfilled demand", "unfulfilled_demand"),
        ("Expired units", "expired_units"),
        ("Units transfused", "transfused"),
        ("Units transferred in", "transfer_in"),
        ("Stockout records", "stockout_records"),
        ("Ending inventory", "ending_inventory"),
    ]

    for label, column in metrics:
        difference = int(proposed[column] - reference[column])
        report.append(f"- **{label}:** {difference:+,}")

    report.extend([
        "",
        "## Controls and validation",
        "",
        "- Both policies start with identical initial inventory.",
        "- Regular demand and emergency events use the same "
        "event-specific random streams for both policies.",
        "- Replenishment and expiry also use aligned random streams, "
        "while outcomes respond to each policy's evolving inventory.",
        "- Inventory balance, non-negative closing stock, demand "
        "accounting, row uniqueness, and transfer conservation passed "
        "for both simulations.",
        "",
        "## Interpretation and limitations",
        "",
        "The reference policy is an explicitly defined comparator, "
        "not the original historical implementation. Differences "
        "measure performance under these simulation assumptions only. "
        "They do not establish real-world clinical effectiveness.",
        "",
        "Expiry is an aggregate approximation, not unit-level shelf-life "
        "tracking. Transfer eligibility is based on the configured "
        "same-blood-group thresholds; this prototype does not validate "
        "clinical compatibility, transport time, or operational capacity.",
        "",
        "## Output files",
        "",
        "- `probabilistic_reference.csv`",
        "- `shortage_prioritized.csv`",
        "- `policy_summary.csv`",
        "- `transfer_policy_experiment.md`",
        "",
    ])

    report_path = DOCS_DIR / "transfer_policy_experiment.md"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print("\n" + "=" * 60)
    print("TRANSFER POLICY EXPERIMENT COMPLETE")
    print("=" * 60)
    print(summary_df.to_string(index=False))
    print(f"\nSummary CSV: {summary_path}")
    print(f"Report:      {report_path}")
    print("\nBoth policy simulations passed validation.")


if __name__ == "__main__":
    main()
