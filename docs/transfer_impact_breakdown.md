# HERA — Redistribution Impact by Hospital and Blood Group

## Design

- Seeds: 42–51 (10 seeds).
- Donor reserves: [20, 25, 30].
- Total simulations: 30.
- Comparisons are paired within each seed.
- Negative unmet-demand differences mean fewer unfulfilled units than reserve 20; positive differences mean more.
- Data are synthetic and do not establish clinical effectiveness.

## Overall mean outcomes

| Reserve | Requested | Unfulfilled | Fulfillment (%) | Expired | Transfers | Stockout records |
|---:|---:|---:|---:|---:|---:|---:|
| 20 | 64701.3 | 416.2 | 99.3570 | 2642.4 | 165.8 | 136.2 |
| 25 | 64701.3 | 415.6 | 99.3579 | 2639.2 | 104.8 | 136.3 |
| 30 | 64701.3 | 417.7 | 99.3546 | 2637.9 | 74.7 | 136.9 |

## Hospital and blood-group unmet-demand impact

Changes are compared with reserve 20. A category's mean change is averaged over the 10 paired seeds.

| Level | Category | Comparison | Mean change | Improved seeds | Unchanged | Worsened seeds |
|---|---|---|---:|---:|---:|---:|
| blood_group | A+ | 25 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | A+ | 30 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | A- | 25 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | A- | 30 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | AB+ | 25 vs 20 | -1.70 | 6 | 0 | 4 |
| blood_group | AB+ | 30 vs 20 | 0.30 | 6 | 0 | 4 |
| blood_group | AB- | 25 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | AB- | 30 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | B+ | 25 vs 20 | -0.50 | 1 | 9 | 0 |
| blood_group | B+ | 30 vs 20 | -0.40 | 1 | 8 | 1 |
| blood_group | B- | 25 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | B- | 30 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | O+ | 25 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | O+ | 30 vs 20 | 0.00 | 0 | 10 | 0 |
| blood_group | O- | 25 vs 20 | 1.60 | 2 | 2 | 6 |
| blood_group | O- | 30 vs 20 | 1.60 | 2 | 2 | 6 |
| hospital_id | 1 | 25 vs 20 | 0.40 | 5 | 1 | 4 |
| hospital_id | 1 | 30 vs 20 | -0.20 | 6 | 0 | 4 |
| hospital_id | 2 | 25 vs 20 | 0.00 | 4 | 2 | 4 |
| hospital_id | 2 | 30 vs 20 | -0.10 | 4 | 2 | 4 |
| hospital_id | 3 | 25 vs 20 | 1.60 | 4 | 0 | 6 |
| hospital_id | 3 | 30 vs 20 | 0.80 | 4 | 0 | 6 |
| hospital_id | 4 | 25 vs 20 | 0.10 | 3 | 4 | 3 |
| hospital_id | 4 | 30 vs 20 | 2.30 | 2 | 3 | 5 |
| hospital_id | 5 | 25 vs 20 | -2.70 | 7 | 0 | 3 |
| hospital_id | 5 | 30 vs 20 | -1.30 | 8 | 0 | 2 |

## Interpretation

- These results describe the configured simulation, not real hospitals.
- A group-level increase in unmet demand is a signal to investigate, not proof that the threshold caused a clinical risk.
- Check both the mean paired change and how consistently it appears across seeds.
- Do not select a threshold using unmet demand alone; review expiry, stockout records, inventory, and transfer volume together.

## Output files

- `hospital_seed_results.csv`
- `blood_group_seed_results.csv`
- `overall_seed_results.csv`
- `hospital_paired_differences.csv`
- `blood_group_paired_differences.csv`
- `unfulfilled_demand_impact_summary.csv`
