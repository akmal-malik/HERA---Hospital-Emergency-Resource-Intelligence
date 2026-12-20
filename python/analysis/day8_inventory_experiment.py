
"""HERA Day 8: Controlled inventory-position experiment.

Compares immediate replenishment with two-day delivery.
Uses synthetic data and event-specific random streams.
Not clinical validation.
"""

import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import python.analysis.compare_transfer_policies as base


OUTPUT_DIR = PROJECT_ROOT / "dashboard" / "day8_inventory_experiment"
DOCS_DIR = PROJECT_ROOT / "docs"

SEEDS = range(42, 52)
LEAD_TIME_DAYS = 2
IMMEDIATE = "immediate_delivery"
DELAYED = "two_day_delay"


def simulate(seed, mode):
    if mode not in {IMMEDIATE, DELAYED}:
        raise ValueError(f"Unknown mode: {mode}")

    original_seed = base.RANDOM_SEED
    base.RANDOM_SEED = seed

    try:
        inventory = {
            (hospital, group): base.calculate_initial_stock(hospital, group)
            for hospital in base.HOSPITAL_IDS
            for group in base.BLOOD_GROUPS
        }

        pending = defaultdict(int)
        outstanding = defaultdict(int)
        records = []
        date = base.START_DATE

        while date <= base.END_DATE:
            date_key = date.isoformat()
            arrivals = {}

            for hospital in base.HOSPITAL_IDS:
                for group in base.BLOOD_GROUPS:
                    key = (hospital, group)
                    arrival_key = (date_key, hospital, group)
                    received_today = pending.pop(arrival_key, 0)
                    arrivals[key] = received_today
                    outstanding[key] -= received_today

            transfers_in, transfers_out = base.generate_transfer_candidates(
                inventory
            )
            next_inventory = {}

            for hospital in base.HOSPITAL_IDS:
                hospital_type = base.HOSPITAL_PROFILES[hospital][
                    "hospital_type"
                ]

                for group in base.BLOOD_GROUPS:
                    key = (hospital, group)
                    opening = inventory[key]
                    received = arrivals[key]

                    expected = base.calculate_expected_demand(
                        hospital, group, date
                    )
                    regular = base.poisson_like_demand(
                        expected,
                        base.cell_rng(date, hospital, group, "regular"),
                    )
                    emergency = base.emergency_demand(
                        hospital,
                        regular,
                        base.cell_rng(date, hospital, group, "emergency"),
                    )
                    requested = regular + emergency

                    transfer_in = transfers_in.get(key, 0)
                    transfer_out = transfers_out.get(key, 0)

                    # Immediate deliveries are available on the order date.
                    # Delayed deliveries are only available when their
                    # scheduled arrival date is reached.
                    if mode == IMMEDIATE:
                        order_stock = opening
                    else:
                        order_stock = opening + received + outstanding[key]

                    order_quantity = base.replenishment(
                        order_stock,
                        expected,
                        base.cell_rng(date, hospital, group, "replenishment"),
                    )

                    if mode == IMMEDIATE:
                        received += order_quantity
                    elif order_quantity:
                        arrival_date = date + pd.Timedelta(
                            days=LEAD_TIME_DAYS
                        )
                        pending[
                            (arrival_date.isoformat(), hospital, group)
                        ] += order_quantity
                        outstanding[key] += order_quantity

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
                        base.cell_rng(date, hospital, group, "expiry"),
                    )
                    expired = min(expired, max(available - transfused, 0))

                    closing = (
                        opening + received + transfer_in
                        - transfused - expired - transfer_out
                    )
                    unfulfilled = requested - transfused

                    records.append({
                        "date": date_key,
                        "hospital_id": hospital,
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
                    next_inventory[key] = closing

            inventory = next_inventory
            date += pd.Timedelta(days=1)

        df = pd.DataFrame(records)
        validate(df, mode, seed)

        summary = base.summarize(df, f"{mode}_seed_{seed}")
        summary["seed"] = seed
        summary["delivery_mode"] = mode
        summary["total_orders"] = int(df["units_ordered"].sum())
        summary["actual_year_end_inventory"] = int(
            df.loc[df["date"] == df["date"].max(), "closing_stock"].sum()
        )
        summary["pending_units_at_end"] = int(
            df.loc[df["date"] == df["date"].max(), "pending_orders"].sum()
        )
        return df, summary

    finally:
        base.RANDOM_SEED = original_seed


def validate(df, mode, seed):
    label = f"{mode}, seed {seed}"
    balance = (
        df["opening_stock"]
        + df["units_received"]
        + df["units_transferred_in"]
        - df["units_transfused"]
        - df["units_expired"]
        - df["units_transferred_out"]
    )

    assert len(df) == 14600, f"{label}: wrong row count"
    assert not df.duplicated(
        ["date", "hospital_id", "blood_group"]
    ).any(), f"{label}: duplicate daily records"
    assert (df["closing_stock"] == balance).all(), (
        f"{label}: inventory balance failed"
    )
    assert (df["closing_stock"] >= 0).all()
    assert (df["unfulfilled_demand"] ==
            df["units_requested"] - df["units_transfused"]).all()

    daily_in = df.groupby("date")["units_transferred_in"].sum()
    daily_out = df.groupby("date")["units_transferred_out"].sum()
    assert daily_in.equals(daily_out), f"{label}: transfer conservation failed"

    if mode == DELAYED:
        ordered = df.sort_values(
            ["hospital_id", "blood_group", "date"]
        ).copy()
        expected_receipts = ordered.groupby(
            ["hospital_id", "blood_group"]
        )["units_ordered"].shift(LEAD_TIME_DAYS).fillna(0).astype(int)

        assert (
            ordered["units_received"].to_numpy()
            == expected_receipts.to_numpy()
        ).all(), f"{label}: delivery timing failed"

        total_orders = int(df["units_ordered"].sum())
        total_received = int(df["units_received"].sum())
        pending_end = int(
            df.loc[df["date"] == df["date"].max(), "pending_orders"].sum()
        )
        assert total_orders - total_received == pending_end, (
            f"{label}: order accounting failed"
        )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    summaries = []

    for seed in SEEDS:
        for mode in (IMMEDIATE, DELAYED):
            print(f"Running seed {seed}: {mode}")
            df, summary = simulate(seed, mode)
            summaries.append(summary)
            path = OUTPUT_DIR / f"{mode}_seed_{seed}.csv"
            df.to_csv(path, index=False)
            print(f"  PASS: {len(df):,} rows -> {path.name}")

    results = pd.DataFrame(summaries)
    results.to_csv(OUTPUT_DIR / "per_seed_results.csv", index=False)

    metrics = [
        "unfulfilled_demand",
        "fulfillment_rate_pct",
        "expired_units",
        "transfer_in",
        "stockout_records",
        "transfused",
        "total_orders",
        "actual_year_end_inventory",
        "pending_units_at_end",
    ]

    aggregate = results.groupby("delivery_mode")[metrics].agg(
        ["mean", "std", "min", "max"]
    ).round(4)
    aggregate.to_csv(OUTPUT_DIR / "aggregate_summary.csv")

    print("\n=== Mean results across 10 seeds ===")
    print(results.groupby("delivery_mode")[metrics].mean().round(4).to_string())
    print(f"\nResults saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
