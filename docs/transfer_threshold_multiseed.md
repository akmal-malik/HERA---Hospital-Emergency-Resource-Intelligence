# HERA Multi-Seed Donor Reserve Sensitivity Analysis

## Experiment design

- Random seeds: 42 through 51 (10 seeds).
- Donor reserve thresholds: [20, 25, 30].
- Total simulations: 30.
- Within each seed, all thresholds share the same event-specific random streams.
- Inventory, replenishment, and expiry evolve under each threshold's own inventory trajectory.
- All simulations passed the configured inventory, demand, record uniqueness, and transfer-conservation checks.

## Aggregate results

Values below are means across seeds; variation is available in `aggregate_summary.csv`.

| Reserve | Mean unfulfilled | Mean fulfillment rate | Mean expired | Mean transfers | Mean stockout records |
|---:|---:|---:|---:|---:|---:|
| 20 | 416.20 | 99.3570% | 2642.40 | 165.80 | 136.20 |
| 25 | 415.60 | 99.3579% | 2639.20 | 104.80 | 136.30 |
| 30 | 417.70 | 99.3546% | 2637.90 | 74.70 | 136.90 |

## Paired differences

A negative difference means the higher-reserve setting produced a lower value for that metric than reserve 20. For fulfillment rate, negative means worse.

| Comparison | Metric | Mean difference | Seeds improved | Unchanged | Worsened |
|---|---|---:|---:|---:|---:|
| 25 vs 20 | unfulfilled_demand | -0.6000 | 6 | 0 | 4 |
| 25 vs 20 | fulfillment_rate_pct | 0.0009 | 6 | 0 | 4 |
| 25 vs 20 | expired_units | -3.2000 | 7 | 0 | 3 |
| 25 vs 20 | transfer_in | -61.0000 | 10 | 0 | 0 |
| 25 vs 20 | stockout_records | 0.1000 | 4 | 1 | 5 |
| 25 vs 20 | ending_inventory | -114.2000 | 8 | 0 | 2 |
| 25 vs 20 | transfused | 0.6000 | 4 | 0 | 6 |
| 30 vs 20 | unfulfilled_demand | 1.5000 | 5 | 0 | 5 |
| 30 vs 20 | fulfillment_rate_pct | -0.0023 | 5 | 0 | 5 |
| 30 vs 20 | expired_units | -4.5000 | 8 | 0 | 2 |
| 30 vs 20 | transfer_in | -91.1000 | 10 | 0 | 0 |
| 30 vs 20 | stockout_records | 0.7000 | 4 | 0 | 6 |
| 30 vs 20 | ending_inventory | -152.4000 | 8 | 0 | 2 |
| 30 vs 20 | transfused | -1.5000 | 5 | 0 | 5 |

## Interpretation cautions

Ten seeds provide a useful initial robustness check, not proof of universal performance. The results depend on the synthetic demand, replenishment, transfer, and expiry rules.
The reserve values are simulation parameters, not clinical recommendations. The expiry model is aggregate and does not track individual units or actual shelf lives.

The preferred threshold should be assessed using unmet demand, fulfillment, expiry, stockouts, and transfer volume together.

## Output files

- `per_seed_results.csv`
- `aggregate_summary.csv`
- `paired_differences.csv`
