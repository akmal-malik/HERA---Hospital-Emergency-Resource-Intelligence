
"""HERA Day 7: Immediate vs delayed replenishment delivery.

Compares:
1. Immediate replenishment (existing simulation behaviour).
2. Two-day delayed replenishment with pending orders.

Uses synthetic data and event-specific random streams.
This is not clinical validation.
"""

import sys
from collections import defaultdict
from pathlib import Path
from tokenize import group
from turtle import mode

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import python.analysis.compare_transfer_policies as base


OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "delayed_delivery_experiment"
DOCS_DIR = PROJECT_ROOT / "docs"

SEEDS = list(range(42, 52))
POLICY = "shortage_prioritized"
LEAD_TIME_DAYS = 2

IMMEDIATE = "immediate_delivery"
DELAYED = "two_day_delay"


def simulate_delivery_mode(seed, mode):
    """Simulate one delivery mode without modifying the base simulator."""

    if mode not in {IMMEDIATE, DELAYED}:
        raise ValueError(f"Unknown delivery mode: {mode}")

    original_seed = base.RANDOM_SEED
    base.RANDOM_SEED = seed

    try:
        inventory = {
            (hospital_id, group): base.calculate_initial_stock(
                hospital_id, group
            )
            for hospital_id in base.HOSPITAL_IDS
            for group in base.BLOOD_GROUPS
        }

        # Queue scheduled arrivals by (arrival date, hospital, blood group).
        pending = defaultdict(int)
        outstanding = defaultdict(int)
        records = []
        current_date = base.START_DATE

        while current_date <= base.END_DATE:
            date_key = current_date.isoformat()

            # Deliver orders scheduled to arrive today.
            arrivals_today = {}
            for hospital_id in base.HOSPITAL_IDS:
                for group in base.BLOOD_GROUPS:
                    key = (hospital_id, group)
                    arrival_key = (date_key, hospital_id, group)
                    arrived = pending.pop(arrival_key, 0)
                    arrivals_today[key] = arrived
                    outstanding[key] -= arrived

            # Keep the existing transfer policy.
            transfers_in, transfers_out = (
                base.generate_transfer_candidates(inventory)
            )

            daily_closing_inventory = {}

            for hospital_id in base.HOSPITAL_IDS:
                hospital_type = base.HOSPITAL_PROFILES[hospital_id][
                    "hospital_type"
                ]

                for group in base.BLOOD_GROUPS:
                    key = (hospital_id, group)
                    opening = inventory[key]
                    expected = base.calculate_expected_demand(
                        hospital_id, group, current_date
                    )

                    regular = base.poisson_like_demand(
                        expected,
                        base.cell_rng(
                            current_date, hospital_id, group, "regular"
                        ),
                    )
                    emergency = base.emergency_demand(
                        hospital_id,
                        regular,
                        base.cell_rng(
                            current_date, hospital_id, group, "emergency"
                        ),
                    )
                    requested = regular + emergency

                    transfer_in = transfers_in.get(key, 0)
                    transfer_out = transfers_out.get(key, 0)

                    # Only deliveries that arrive today count as received.
                    received = arrivals_today[key]

                    available = max(
                        opening + received + transfer_in - transfer_out,
                        0,
                    )
                    transfused = min(requested, available)

                    expired = base.expiry(
                        opening,
                        received,
                        transfer_in,
                        transfused,
                        base.cell_rng(
                            current_date, hospital_id, group, "expiry"
                        ),
                    )
                    expired = min(
                        expired,
                        max(available - transfused, 0),
                    )

                    closing = max(
                        opening + received + transfer_in
                        - transfused - expired - transfer_out,
                        0,
                    )
                    unfulfilled = requested - transfused


                    # Immediate mode uses physical opening stock.
                    # Delayed mode also considers arrivals today and orders
                    # still in transit.
                    stock_for_replenishment = opening

                    if mode == DELAYED:
                        stock_for_replenishment = (
                            opening
                            + received
                            + outstanding[key]
                        )

                    order_quantity = base.replenishment(
                        stock_for_replenishment,
                        expected,
                        base.cell_rng(
                            current_date,
                            hospital_id,
                            group,
                            "replenishment",
                        ),
                    )


                    # Keep the same replenishment decision rule in both modes.
                    # The delayed mode changes only when the order arrives.
                    if mode == IMMEDIATE:
                        # Match the original model: replenishment is received
                        # on the same day, and therefore enters today's stock.
                        # Correct the current day's balance by including it.
                        received += order_quantity
                        available = max(
                            opening + received + transfer_in - transfer_out,
                            0,
                        )
                        transfused = min(requested, available)
                        expired = base.expiry(
                            opening,
                            received,
                            transfer_in,
                            transfused,
                            base.cell_rng(
                                current_date,
                                hospital_id,
                                group,
                                "expiry",
                            ),
                        )
                        expired = min(
                            expired,
                            max(available - transfused, 0),
                        )
                        closing = max(
                            opening + received + transfer_in
                            - transfused - expired - transfer_out,
                            0,
                        )
                        unfulfilled = requested - transfused

                    elif order_quantity > 0:
                        arrival_date = (
                            current_date + pd.Timedelta(days=LEAD_TIME_DAYS)
                        )
                        pending[
                            (
                                arrival_date.isoformat(),
                                hospital_id,
                                group,
                            )
                        ] += order_quantity
                        outstanding[key] += order_quantity

                    records.append({
                        "date": date_key,
                        "hospital_id": hospital_id,
                        "hospital_type": hospital_type,
                        "blood_group": group,
                        "opening_stock": opening,
                        "units_received": received,
                        "units_ordered": order_quantity,
                        "pending_orders": outstanding[key],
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

        df = pd.DataFrame(records)
        validate_experiment(df, mode, seed)
        summary = base.summarize(df, f"{mode}_seed_{seed}")
        summary["seed"] = seed
        summary["delivery_mode"] = mode
        summary["total_orders"] = int(df["units_ordered"].sum())
        summary["pending_units_at_end"] = int(
            df.groupby(["hospital_id", "blood_group"])[
                "pending_orders"
            ].last().sum()
        )
        return df, summary

    finally:
        base.RANDOM_SEED = original_seed


def validate_experiment(df, mode, seed):
    """Validate daily stock balances and nonnegative quantities."""

    label = f"{mode}, seed {seed}"
    balance = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
        - df["units_transfused"]
        - df["units_expired"]
        - df["units_transferred_out"]
    )

    assert len(df) == 14600, f"{label}: unexpected row count"
    assert not df.duplicated(
        ["date", "hospital_id", "blood_group"]
    ).any(), f"{label}: duplicate rows"
    assert (df["closing_stock"] == balance).all(), (
        f"{label}: inventory balance failed"
    )
    assert (df["closing_stock"] >= 0).all()
    assert (df["units_received"] >= 0).all()
    assert (df["units_ordered"] >= 0).all()
    assert (
        df["unfulfilled_demand"]
        == df["units_requested"] - df["units_transfused"]
    ).all()

    # Transfers must conserve units across the whole system each day.
    daily_transfer_in = df.groupby("date")["units_transferred_in"].sum()
    daily_transfer_out = df.groupby("date")["units_transferred_out"].sum()
    assert daily_transfer_in.equals(daily_transfer_out), (
        f"{label}: transfer conservation failed"
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    summaries = []

    for seed in SEEDS:
        for mode in (IMMEDIATE, DELAYED):
            print(f"Running seed {seed}: {mode}")
            df, summary = simulate_delivery_mode(seed, mode)
            summaries.append(summary)

            output = OUTPUT_DIR / f"{mode}_seed_{seed}.csv"
            df.to_csv(output, index=False)
            print(f"  Validated {len(df):,} rows -> {output.name}")

    results = pd.DataFrame(summaries)
    results.to_csv(OUTPUT_DIR / "per_seed_results.csv", index=False)

    metrics = [
        "unfulfilled_demand",
        "fulfillment_rate_pct",
        "expired_units",
        "transfer_in",
        "stockout_records",
        "ending_inventory",
        "transfused",
        "total_orders",
        "pending_units_at_end",
    ]

    aggregate = results.groupby("delivery_mode")[metrics].agg(
        ["mean", "std", "min", "max"]
    ).round(4)
    aggregate.to_csv(OUTPUT_DIR / "aggregate_summary.csv")

    print("\n=== Mean results across 10 seeds ===")
    print(results.groupby("delivery_mode")[metrics].mean().round(4).to_string())
    print(f"\nSaved results in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
