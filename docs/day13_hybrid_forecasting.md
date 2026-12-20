# HERA — Day 13: Leakage-Safe Hybrid Forecasting

## Objective

Test whether selecting between the 7-day moving average and Random Forest using prior demand signals improves forecast accuracy.

## Method

Both models and three hybrid thresholds were evaluated on the same 1,200 observations from the December 2025 test period.

The hybrid uses lagged demand and a preceding seven-day baseline to select a forecast. It does not use the target day's actual demand for model selection.

## Results

| Model | Overall MAE | Overall RMSE | Spike MAE |
|---|---:|---:|---:|
| 7-day moving average | 1.8770 | 2.5881 | 5.0261 |
| Random Forest | 2.0121 | 2.5959 | 3.9538 |
| Hybrid 0.5 SD | 1.9362 | 2.6109 | 4.6719 |
| Hybrid 1.0 SD | 1.9143 | 2.6097 | 4.8520 |
| Hybrid 1.5 SD | 1.9037 | 2.6088 | 4.9028 |

## Findings

The 7-day moving average remains the best overall model. The 1.5 SD hybrid had the best overall MAE among the tested hybrids, but it still performed worse than the moving average.

Random Forest was more accurate on retrospective spike observations, but none of the hybrid rules fully resolved spike underforecasting.

## Limitations

- The dataset is synthetic.
- Results come from one test period.
- The spike labels are retrospective evaluation labels, not advance warning signals.
- Model selection on the same test period can encourage overfitting.
- Forecast accuracy does not by itself establish better inventory outcomes.

## Output Artifacts

- `dashboard/day13_hybrid_forecasting/hybrid_model_comparison.csv`
- `dashboard/day13_hybrid_forecasting/hybrid_selection_summary.csv`
- `dashboard/day13_hybrid_forecasting/hybrid_detailed_predictions.csv`

## Conclusion

The moving average remains HERA's forecasting benchmark. The hybrid strategies will not be adopted unless further validation demonstrates a meaningful improvement.