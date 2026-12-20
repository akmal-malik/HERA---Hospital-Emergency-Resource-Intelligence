# HERA — Day 15: Operational Risk Analysis

## Objective

Examine how forecast errors relate to existing inventory outcomes in the synthetic blood-bank dataset.

## Evaluation scope

- Period: July 1–December 31, 2025
- Matched prediction records: 7,360
- Forecast models: Naive, 7-day moving average, exponential smoothing, Random Forest, and XGBoost

## Overall forecasting performance

Random Forest achieved the lowest pooled MAE (1.8914), RMSE (2.5767), and WAPE (45.8740%) across the six validation months.

## Operational findings

Within the evaluated records:

- 81 records had unfulfilled demand.
- 113 records had zero closing stock.
- 808 records had recorded expiry.
- 113 records had either unfulfilled demand or zero closing stock.

For Random Forest, the MAE was 7.5518 on records with unfulfilled demand, compared with 1.8284 on records without unfulfilled demand.

On all 81 records with unfulfilled demand, the model underforecast actual demand. Its MAE on zero-closing-stock records was 6.6091.

## Interpretation

Inventory-risk records coincide with substantially larger forecasting errors. These associations warrant further investigation but do not establish causation. The forecasting models did not control the inventory simulation.

The zero-closing-stock and combined operational-risk counts were identical in this evaluation. Their relationship should be checked before treating them as separate indicators.

The dataset is synthetic; these findings do not demonstrate clinical effectiveness or real-world reductions in shortages or expiry.

## Outputs

Results are saved in `dashboard/day15_operational_risk/`:

- `overall_forecast_performance.csv`
- `forecast_errors_by_operational_risk.csv`
- `monthly_forecast_performance.csv`
- `rf_underforecast_unfulfilled_demand_cases.csv`

## Next steps

1. Investigate the overlap between unfulfilled demand and zero closing stock.
2. Develop inventory-risk indicators that combine forecasts with stock information.
3. Integrate forecasting and inventory analysis into the HERA Streamlit dashboard.
