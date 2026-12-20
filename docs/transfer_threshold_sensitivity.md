# HERA Donor Reserve Threshold Sensitivity Analysis

## Purpose

Evaluate how the donor reserve threshold affects the current shortage-prioritized transfer policy under controlled synthetic simulation inputs.

## Experimental settings

- Donor reserve thresholds: 20, 25, and 30 units.
- Recipient threshold and prioritization remain unchanged.
- All settings use the same initial inventory and aligned event-specific random streams.
- Inventory and replenishment evolve independently under each policy setting.
- All three simulations must pass inventory and transfer checks.

## Results

| policy     |   records |   requested |   transfused |   unfulfilled_demand |   fulfillment_rate_pct |   expired_units |   transfer_in |   transfer_out |   stockout_records |   ending_inventory |   donor_reserve_threshold |
|:-----------|----------:|------------:|-------------:|---------------------:|-----------------------:|----------------:|--------------:|---------------:|-------------------:|-------------------:|--------------------------:|
| reserve_20 |     14600 |       64640 |        64264 |                  376 |                99.4183 |            2697 |           158 |            158 |                130 |             237179 |                        20 |
| reserve_25 |     14600 |       64640 |        64274 |                  366 |                99.4338 |            2708 |           103 |            103 |                126 |             236965 |                        25 |
| reserve_30 |     14600 |       64640 |        64279 |                  361 |                99.4415 |            2707 |            71 |             71 |                125 |             237049 |                        30 |

## Difference from the 20-unit reserve

### 25-unit reserve

- Unfulfilled demand: -10
- Expired units: +11
- Units transfused: +10
- Units transferred: -55
- Stockout records: -4
- Ending inventory: -214

### 30-unit reserve

- Unfulfilled demand: -15
- Expired units: +10
- Units transfused: +15
- Units transferred: -87
- Stockout records: -5
- Ending inventory: -130

## Interpretation

A higher reserve can reduce donor depletion but may also reduce transfers available to shortage hospitals. The best setting should be judged by unmet demand, expiry, stockouts, and transfer volume together—not transfer volume alone.

These values are simulation parameters, not clinical guidance. Results do not establish real-world clinical effectiveness. Expiry remains an aggregate approximation.

## Output files

- `dashboard/transfer_threshold_sensitivity/reserve_20.csv`
- `dashboard/transfer_threshold_sensitivity/reserve_25.csv`
- `dashboard/transfer_threshold_sensitivity/reserve_30.csv`
- `dashboard/transfer_threshold_sensitivity/sensitivity_summary.csv`
- `docs/transfer_threshold_sensitivity.md`
