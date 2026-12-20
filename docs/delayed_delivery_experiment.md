# HERA Day 7 — Delayed Delivery Experiment

## Objective

Evaluate how a two-day replenishment delivery delay affects simulated
blood inventory, demand fulfillment, stockouts, expiry, and transfers.

This experiment uses synthetic data and is not clinical validation.

## Experimental design

- Simulation period: 2025-01-01 to 2025-12-31
- Hospitals: 5
- Blood groups: 8
- Records per simulation: 14,600
- Random seeds: 42–51
- Immediate-delivery mode: replenishment is available on the order date.
- Delayed-delivery mode: orders arrive two days after ordering.
- Transfer policy: shortage-prioritized transfers.
- Demand and other stochastic events use event-specific random streams.

The delayed mode accounts for stock in transit when making replenishment
decisions. Consequently, this comparison is not a perfectly isolated
change to delivery timing: the replenishment decision can differ because
pipeline inventory is considered.

## Mean results across 10 seeds

| Metric | Immediate delivery | Two-day delay |
|---|---:|---:|
| Unfulfilled demand | 416.2 | 7,059.1 |
| Fulfillment rate (%) | 99.3570 | 89.0902 |
| Expired units | 2,642.4 | 1,540.7 |
| Transfers received | 165.8 | 3,710.9 |
| Stockout records | 136.2 | 1,964.7 |
| Units transfused | 64,285.1 | 57,642.2 |
| Total units ordered | 66,410.9 | 58,748.0 |
| Pending units at year-end | 0.0 | 379.6 |

Note: the existing `ending_inventory` summary metric is the sum of daily
closing inventory over the entire year, not the physical stock remaining
on December 31. It should not be interpreted as year-end inventory.

## Validation

- All 20 simulations completed with 14,600 records each.
- Daily inventory balance checks passed.
- Transfer conservation checks passed.
- For all 10 delayed-delivery seeds, each day's receipts matched the
  orders from two days earlier.
- For all 10 seeds, total orders minus total receipts equaled pending
  orders at year-end.

## Interpretation

The delayed-delivery scenario had lower fulfillment and more stockout
records in these simulations. It also had fewer expired units and
substantially more transfers.

These results suggest that replenishment timing and pipeline inventory
can materially affect the simulated system. The transfer increase is
consistent with the simulation responding to shortages, but does not
establish that the policy would be suitable for real hospitals.

## Limitations

1. All results are synthetic, not observed hospital outcomes.
2. The comparison is not a perfectly isolated delivery-delay experiment:
   the delayed mode considers inventory in transit when calculating
   replenishment, whereas the immediate baseline uses opening stock.
3. Expiry is an aggregate approximation, not a unit-level blood-bag
   shelf-life model.
4. The replenishment rule and transfer policy are simplified.
5. Ten seeds provide useful scenario comparisons but do not establish
   clinical effectiveness or real-world optimality.

## Output files

Results are saved in:
`dashboard/delayed_delivery_experiment/`

The per-seed summary is:
`dashboard/delayed_delivery_experiment/per_seed_results.csv`

Aggregate metrics are saved in:
`dashboard/delayed_delivery_experiment/aggregate_summary.csv`

## Conclusion

The delayed-delivery simulation and its timing/accounting checks passed
for all 10 seeds. The results show a substantial simulated reduction in
fulfillment under the delayed mode, alongside changes in transfers and
expiry. Because the ordering logic differs between modes, these findings
should be treated as preliminary rather than attributed solely to
delivery timing.
