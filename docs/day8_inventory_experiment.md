# HERA Day 8 — Inventory and Delayed Delivery Experiment

## Objective

Compare immediate replenishment delivery with a two-day delivery delay,
including actual year-end inventory and outstanding orders.

This experiment uses synthetic data and is not clinical validation.

## Experimental setup

- Simulation period: January 1–December 31, 2025
- Hospitals: 5
- Blood groups: 8
- Rows per simulation: 14,600
- Random seeds: 42–51
- Delivery modes: immediate delivery and two-day delay
- Transfer policy: shortage-prioritized
- Delayed replenishment decisions consider on-hand inventory, today's
  arrivals, and outstanding orders in transit.

The immediate mode retains the established opening-stock replenishment
rule. Therefore, this compares two operational scenarios; it does not
isolate delivery timing as the only changing factor.

## Mean results across 10 seeds

| Metric | Immediate delivery | Two-day delay |
|---|---:|---:|
| Unfulfilled demand | 416.2 | 7,059.1 |
| Fulfillment rate (%) | 99.3570 | 89.0902 |
| Expired units | 2,642.4 | 1,540.7 |
| Units transferred in | 165.8 | 3,710.9 |
| Stockout records | 136.2 | 1,964.7 |
| Units transfused | 64,285.1 | 57,642.2 |
| Total units ordered | 66,410.9 | 58,748.0 |
| Actual year-end inventory | 673.4 | 375.5 |
| Pending units at year-end | 0.0 | 379.6 |

Values are means across the ten simulation seeds.

## Validation

- All 20 simulations completed with 14,600 rows each.
- Duplicate daily records were checked.
- Daily inventory balance and nonnegative closing stock were checked.
- Unfulfilled demand was checked against requests minus transfusions.
- Transfer conservation was checked daily.
- For all delayed-mode seeds, receipts were checked against orders from
  two days earlier.
- For all delayed-mode seeds, total orders minus total receipts was
  checked against pending orders at year-end.

## Interpretation

The two-day delivery scenario had lower mean fulfillment, higher unmet
demand, more stockout records, and substantially more transfer activity.
It also had lower mean expiry and lower actual year-end inventory.

Lower expiry should not be interpreted as an improvement by itself:
it may reflect reduced availability and fewer units transfused.

The results are consistent with replenishment delays creating pressure
on the simulated inventory system. However, the different replenishment
decision inputs mean the observed differences cannot be attributed
solely to delivery timing.

## Limitations

1. The data is synthetic, not real hospital data.
2. The immediate and delayed modes use different replenishment inputs.
3. Expiry is an aggregate approximation, not unit-level shelf-life
   tracking.
4. Transfer and replenishment policies are simplified.
5. Results do not establish clinical effectiveness or real-world
   optimality.
6. Ten seeds provide scenario comparisons, not proof that a policy is
   optimal.

## Output files

Results are stored in:
`dashboard/day8_inventory_experiment/`

- `per_seed_results.csv`
- `aggregate_summary.csv`
- `immediate_delivery_seed_42.csv` through `immediate_delivery_seed_51.csv`
- `two_day_delay_seed_42.csv` through `two_day_delay_seed_51.csv`

The summary's `actual_year_end_inventory` is the total closing stock on
December 31. `pending_units_at_end` is the sum of outstanding orders at
the end of the simulation.

## Conclusion

The Day 8 experiment completed and passed its implemented validation
checks across ten seeds. The delayed-delivery scenario showed substantially
lower fulfillment and higher unmet demand and transfer activity in this
synthetic model.

These findings are preliminary. A future experiment should compare
replenishment policies under explicitly matched assumptions before
drawing conclusions about the isolated effect of delivery timing.
