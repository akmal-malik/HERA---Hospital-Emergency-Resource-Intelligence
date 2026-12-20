# HERA — Day 14: October Forecast Validation

## Objective

Evaluate the existing forecasting models on October 2025 data, using observations before October 1 for training. This provides a second evaluation period alongside the December benchmark examined earlier.

## Experimental setup

- **Training period:** Dates before October 1, 2025
- **Validation period:** October 1–31, 2025
- **Training observations:** 9,720
- **Common validation observations:** 1,240
- **Models:** Naive baseline, 7-day moving average, exponential smoothing, Random Forest, and XGBoost

All models were evaluated on the same validation observations.

## Results

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Random Forest | 1.7555 | 2.3834 | 44.5713% |
| XGBoost | 1.7692 | 2.4489 | 44.9195% |
| 7-day moving average | 1.7976 | 2.4842 | 45.6388% |
| Exponential smoothing | 1.8189 | 2.5167 | 46.1795% |
| Naive baseline | 2.3274 | 3.3273 | 59.0909% |

## Findings

1. Random Forest achieved the lowest MAE, RMSE, and WAPE in the October validation.
2. XGBoost performed closely behind Random Forest.
3. The 7-day moving average remained competitive, with an MAE approximately 2.3% higher than Random Forest.
4. The naive baseline performed substantially worse than the other evaluated approaches.
5. Random Forest's mean signed error was +0.2308 units, indicating slight average overforecasting under the convention forecast minus actual.

## Limitations

- The data are synthetic and do not establish clinical or operational effectiveness.
- December results were already examined during earlier experiments, so October should not be described as a completely untouched final test set.
- Aggregate forecasting metrics do not establish whether a model reduces stockouts, unmet demand, or expired inventory.
- Model selection should consider forecasting errors, especially underforecasting during demand spikes, alongside operational consequences.

## Decision

Retain Random Forest as the leading candidate based on October results, while keeping the 7-day moving average as a strong baseline. Further evaluation should connect forecasts to inventory decisions before claiming operational improvements.

## Output files

Results are saved in `dashboard/day14_validation/`:

- `october_predictions.csv`
- `october_model_comparison.csv`
