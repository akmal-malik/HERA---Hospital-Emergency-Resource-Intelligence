# HERA Transfer Policy Experiment

## Purpose

Compare two transfer rules under controlled synthetic inputs.
This is a simulation experiment, not clinical validation.

## Policies

- **Probabilistic reference:** newly defined 3% daily chance per blood group of one transfer when eligible donor/recipient pairs exist. This is not a recovered historical algorithm.
- **Shortage-prioritized:** the current stock-threshold policy that prioritizes low-stock recipients and high-stock donors.

## Results

| policy                  |   records |   requested |   transfused |   unfulfilled_demand |   fulfillment_rate_pct |   expired_units |   transfer_in |   transfer_out |   stockout_records |   ending_inventory |
|:------------------------|----------:|------------:|-------------:|---------------------:|-----------------------:|----------------:|--------------:|---------------:|-------------------:|-------------------:|
| probabilistic_reference |     14600 |       64640 |        64287 |                  353 |                99.4539 |            2707 |             5 |              5 |                123 |             236925 |
| shortage_prioritized    |     14600 |       64640 |        64264 |                  376 |                99.4183 |            2697 |           158 |            158 |                130 |             237179 |

## Difference: shortage-prioritized minus reference

- **Unfulfilled demand:** +23
- **Expired units:** -10
- **Units transfused:** -23
- **Units transferred in:** +153
- **Stockout records:** +7
- **Ending inventory:** +254

## Controls and validation

- Both policies start with identical initial inventory.
- Regular demand and emergency events use the same event-specific random streams for both policies.
- Replenishment and expiry also use aligned random streams, while outcomes respond to each policy's evolving inventory.
- Inventory balance, non-negative closing stock, demand accounting, row uniqueness, and transfer conservation passed for both simulations.

## Interpretation and limitations

The reference policy is an explicitly defined comparator, not the original historical implementation. Differences measure performance under these simulation assumptions only. They do not establish real-world clinical effectiveness.

Expiry is an aggregate approximation, not unit-level shelf-life tracking. Transfer eligibility is based on the configured same-blood-group thresholds; this prototype does not validate clinical compatibility, transport time, or operational capacity.

## Output files

- `probabilistic_reference.csv`
- `shortage_prioritized.csv`
- `policy_summary.csv`
- `transfer_policy_experiment.md`
