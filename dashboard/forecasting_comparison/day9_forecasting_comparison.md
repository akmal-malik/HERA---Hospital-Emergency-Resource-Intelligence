# HERA — Day 9: Unified Forecasting Model Comparison

## Objective

Compare five demand forecasting approaches on the same held-out dataset to identify a baseline model for HERA's blood inventory intelligence module.

## Dataset and Evaluation

- Dataset: `data/processed/blood_bank_history_2025_processed.csv`
- Target: `units_requested`
- Test period begins: 2 December 2025
- Test observations per model: 1,200
- Evaluation metrics: Mean Absolute Error (MAE), Root Mean Squared Error (RMSE), and Weighted Absolute Percentage Error (WAPE).

The evaluation uses rolling one-step-ahead predictions: earlier actual observations, including observations from the test period, can inform forecasts for subsequent dates.

## Results

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| 7-day moving average | 1.8770 | 2.5881 | 43.7025% |
| Exponential smoothing | 1.9122 | 2.6426 | 44.5225% |
| Random Forest | 2.0121 | 2.5959 | 46.8477% |
| XGBoost | 2.0925 | 2.6761 | 48.7188% |
| Naive baseline | 2.4825 | 3.4913 | 57.7998% |

## Findings

The 7-day moving average achieved the lowest MAE and WAPE. Exponential smoothing was a close second. Random Forest outperformed the naive baseline, while XGBoost did not outperform the simpler moving-average approaches in this experiment.

The moving average is therefore the current benchmark for subsequent experiments, rather than a proven production model.

## Limitations

1. The dataset is synthetic and does not establish clinical or operational validity.
2. The test evaluates rolling one-step-ahead forecasting, not a fixed 30-day forecast made in advance.
3. Results alone do not establish that any model improves stock availability, reduces expiry, or prevents unmet demand.
4. WAPE remains substantial and warrants further error analysis.
5. Model comparisons should be repeated across additional time periods or simulated demand scenarios.

## Output Artifacts

- `dashboard/forecasting_comparison/model_comparison.csv`
- `dashboard/forecasting_comparison/test_predictions.csv`

## Conclusion

The 7-day moving average is the strongest model among the five approaches tested under this evaluation setup. It will serve as HERA's initial forecasting benchmark while further validation and inventory-impact experiments are developed.