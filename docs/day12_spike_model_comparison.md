# HERA — Day 12: Spike Forecast Model Comparison

## Objective

Compare the 7-day moving average and Random Forest on overall demand, spike observations, and non-spike observations.

## Method

Both models were evaluated on the same 1,200 observations from the December 2025 test period. Spike labels were generated from historical demand using the prior seven-day mean plus two prior seven-day standard deviations.

## Results

| Condition | Model | Observations | MAE | RMSE | WAPE |
|---|---|---:|---:|---:|---:|
| Overall | 7-day moving average | 1,200 | 1.8770 | 2.5881 | 43.7025% |
| Overall | Random Forest | 1,200 | 2.0121 | 2.5959 | 46.8477% |
| Spike | 7-day moving average | 93 | 5.0261 | 5.7803 | 59.2432% |
| Spike | Random Forest | 93 | 3.9538 | 5.0436 | 46.6041% |
| Non-spike | 7-day moving average | 1,107 | 1.6125 | 2.1105 | 40.8935% |
| Non-spike | Random Forest | 1,107 | 1.8490 | 2.2733 | 46.8918% |

## Findings

Random Forest reduced MAE on spike observations by approximately 21.4% relative to the moving average. However, it performed worse overall and on non-spike observations.

Random Forest also had a lower overall underforecast rate, but it continued to underforecast most spike observations.

## Limitations

- The dataset is synthetic.
- Spike labels use actual demand for retrospective evaluation and cannot directly serve as advance model-selection signals.
- Forecasting performance does not itself prove better inventory availability or fewer stockouts.

## Output Artifacts

- `dashboard/day12_spike_model_comparison/model_comparison.csv`
- `dashboard/day12_spike_model_comparison/detailed_predictions.csv`
- `dashboard/day12_spike_model_comparison/results_by_hospital_blood_group.csv`

## Conclusion

The moving average remains the overall benchmark. Random Forest is a candidate for further spike-focused experiments, provided model selection can be performed using information available before demand occurs.