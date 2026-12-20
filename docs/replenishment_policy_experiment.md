# HERA Day 6: Replenishment Policy Experiment

## Objective

Evaluate three synthetic replenishment strategies across 10 paired
random seeds (42–51) while retaining the shortage-prioritized transfer
policy.

This experiment is exploratory and is not clinical validation.

## Strategies

- A_current: Existing replenishment logic, including the two-day reorder
  point and probabilistic routine replenishment.
- B_deterministic: Two-day reorder point with deterministic replenishment
  toward the seven-day target; no random routine replenishment.
- C_three_day_reorder: Three-day reorder point with deterministic
  replenishment toward the seven-day target; no random routine
  replenishment.

## Mean results across 10 seeds

| Metric | A: Current | B: Deterministic | C: Three-day |
|---|---:|---:|---:|
| Unfulfilled demand | 416.2 | 455.4 | 270.1 |
| Fulfillment rate (%) | 99.3570 | 99.2963 | 99.5826 |
| Expired units | 2642.4 | 2572.5 | 2957.8 |
| Transfer volume | 165.8 | 186.6 | 39.3 |
| Stockout records | 136.2 | 150.7 | 92.7 |
| Ending inventory | 236539.9 | 233295.0 | 262784.6 |
| Transfused units | 64285.1 | 64245.9 | 64431.2 |

## Findings

1. Strategy C had the lowest mean unfulfilled demand and the fewest
   stockout records.
2. Strategy C outperformed Strategy B on unfulfilled demand and
   stockout records in all 10 seeds.
3. Relative to Strategy B, Strategy C reduced mean unfulfilled demand
   by approximately 40.7% and mean stockout records by approximately
   38.5%.
4. Strategy C also increased mean expired units by approximately 15.0%
   and mean ending inventory by approximately 12.6% relative to B.
5. Strategy C's higher inventory and expiry indicate a trade-off
   between availability and wastage.
6. Strategy B performed worse than the current baseline on mean
   unfulfilled demand and stockout records in this experiment.

## Interpretation and limitations

The comparison between B and C isolates the change from a two-day to a
three-day reorder threshold more cleanly because both strategies use
deterministic replenishment.

The comparison between A and either B or C changes more than one
behavior: A includes probabilistic routine replenishment, while B and
C do not. Differences against A cannot therefore be attributed solely
to the reorder threshold.

The model uses synthetic demand and inventory. Its configured
two-day lead time affects the reorder-point calculation, but deliveries
are applied immediately; actual delivery delays are not simulated.
The aggregate expiry approximation is not unit-level shelf-life
tracking.

These results are not evidence of real-world clinical effectiveness.
The three-day strategy is a candidate for further experimentation,
not a validated operational recommendation.

## Decision

Retain the current baseline as the reference implementation.
Carry Strategy C forward as a candidate for additional sensitivity
testing, with explicit monitoring of expiry, inventory levels, and
unfulfilled demand.

## Outputs

- dashboard/replenishment_policy_experiment/per_seed_results.csv
- dashboard/replenishment_policy_experiment/aggregate_summary.csv
