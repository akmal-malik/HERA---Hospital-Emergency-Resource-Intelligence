# HERA — Day 11: Demand Spike Analysis

## Objective

Evaluate the 7-day moving-average forecast under unusually high demand and test a simple spike-adjustment rule.

## Method

The test dataset contains 1,200 observations from 2–31 December 2025. A spike is defined as actual demand exceeding the prior seven-day mean by more than two prior seven-day standard deviations. Only past observations are used to calculate the threshold.

## Results

| Condition | Observations | MAE | RMSE |
|---|---:|---:|---:|
| Non-spike | 1,113 | 1.6439 | 2.1686 |
| Spike | 87 | 4.8588 | 5.6770 |

The moving average underforecast spike observations by an average of 4.8588 units.

On the 1,080 common observations available for the adjustment comparison:

| Forecast | MAE | RMSE |
|---|---:|---:|
| 7-day moving average | 1.8716 | 2.5894 |
| Experimental spike-adjusted rule | 2.8369 | 3.6685 |

The experimental adjustment increased overall error and was not retained.

## Limitations

- The dataset is synthetic.
- The spike definition is an analytical label, not a guaranteed advance warning.
- Forecast accuracy alone does not establish improvements in inventory availability or reductions in unmet demand.

## Output Artifacts

- `dashboard/demand_spike_analysis/spike_vs_non_spike.csv`
- `dashboard/demand_spike_analysis/spikes_by_hospital_blood_group.csv`
- `dashboard/demand_spike_analysis/largest_demand_spikes.csv`
- `dashboard/demand_spike_analysis/spike_adjustment_comparison.csv`

## Conclusion

Demand spikes are substantially harder to predict than ordinary observations. The tested adjustment worsened overall error, so the 7-day moving average remains the benchmark for subsequent experiments.