# HERA — Real-World Research Data Analysis

## 1. Objective

Explore published Indian blood-demand and supply estimates as external
research context for HERA's Blood Bank Intelligence module.

## 2. Source

Mammen JJ et al. (2022), *The clinical demand and supply of blood in India:
A National level estimation study*, PLOS ONE.

Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0265951

The CSV files are curated transcriptions of selected published findings.
They are not the study's raw facility-level dataset.

## 3. Blood-component demand and supply

| component             |   reported_national_demand_million_units |   reported_supply_as_percent_of_demand |   estimated_demand_supply_gap_percent |   reported_utilization_as_percent_of_supply |   approx_unmet_demand_million_units |
|:----------------------|-----------------------------------------:|---------------------------------------:|--------------------------------------:|--------------------------------------------:|------------------------------------:|
| Whole blood           |                                     6.35 |                                  92.60 |                                  7.40 |                                       98.70 |                                0.47 |
| Red cell concentrates |                                     6.61 |                                  91.70 |                                  8.30 |                                       99.20 |                                0.55 |
| Plasma                |                                     2.21 |                                  86.00 |                                 14.00 |                                       96.80 |                                0.31 |
| Platelets             |                                     2.00 |                                  77.50 |                                 22.50 |                                       97.60 |                                0.45 |
| Cryoprecipitate       |                                     0.22 |                                  92.10 |                                  7.90 |                                       94.60 |                                0.02 |

### Observations

- **Largest reported component demand:** Red cell concentrates
  at 6.61
  million units annually.
- **Lowest reported supply-to-demand ratio:** Platelets
  at 77.5%.
- **Highest reported utilization of supply:** Red cell concentrates
  at 99.2%.
- The supply gap percentage is calculated as 100% minus the reported
  supply-to-demand percentage.
- The approximate unmet-demand figures in the table are derived by applying
  that gap percentage to the reported demand. They are calculations based on
  rounded national estimates, not directly reported unit counts.

### Interpretation

A lower supply-to-demand percentage indicates a larger reported gap between
estimated demand and supply. High utilization percentages indicate that a
large share of reported supply was utilized. These national estimates do not
show how shortages vary by individual hospital, day, or blood group.

## 4. Demand by medical specialty

| specialty                 |   reported_national_demand_million_units |   reported_share_of_total_demand_percent |
|:--------------------------|-----------------------------------------:|-----------------------------------------:|
| Medicine                  |                                      6.0 |                                     41.2 |
| Surgery                   |                                      4.1 |                                     27.9 |
| Obstetrics and gynecology |                                      3.3 |                                     22.4 |
| Pediatrics                |                                      1.2 |                                      8.5 |

### Observation

The largest reported specialty category is **Medicine**,
at 6.0
million units (41.2%
of the reported demand).

The demand values and percentages are rounded figures reported in the article.
They should not be treated as exact, patient-level observations.

## 5. Study-level statistics

| metric                                           |     value | unit                   | status                         |
|:-------------------------------------------------|----------:|:-----------------------|:-------------------------------|
| Facilities included                              |    251    | facilities             | Observed study sample          |
| Beds in included facilities                      |  51562    | beds                   | Observed study sample          |
| Whole-blood demand across included facilities    | 474627    | units                  | Observed study sample          |
| Estimated national whole-blood demand            |     14.61 | million units          | Extrapolated national estimate |
| Estimated demand per bed, crude                  |      9.2  | units per bed per year | Reported estimate              |
| Estimated demand per bed, bed-occupancy adjusted |     11.2  | units per bed per year | Reported estimate              |
| National demand met by supply (overall, rounded) |     93    | percent                | Rounded figure in abstract     |

## 6. Charts generated

- `dashboard/real_world/component_annual_demand.png`
- `dashboard/real_world/component_supply_utilization.png`
- `dashboard/real_world/specialty_annual_demand.png`

## 7. Implications for HERA

This research provides external context for blood-demand and supply patterns
in India. It can inform problem framing, descriptive analysis and the
documentation of real-world relevance.

It does **not** provide the daily hospital-by-blood-group time series,
unit-level expiry records or inter-hospital transfer history needed to
directly evaluate HERA's daily forecasting and redistribution algorithms.

HERA's synthetic data must remain labelled as synthetic. The published
aggregate estimates must remain labelled as research-derived reference data.
The two datasets must not be merged as though they share the same granularity.

## 8. Limitations

1. The curated CSVs contain selected values transcribed from the article.
2. Values include rounded estimates and national extrapolations.
3. The study covers sampled facilities and national estimates; these are
   different levels of evidence and should not be conflated.
4. Aggregate annual values cannot establish daily or hospital-specific
   demand patterns.
5. This analysis is descriptive and does not establish causality or validate
   clinical inventory thresholds.
6. Figures should be checked against the original article before formal
   publication or high-stakes use.

## 9. Conclusion

The curated research data passed the implemented structural and range checks.
The analysis highlights differences in reported component demand, supply
coverage, utilization and specialty demand. It provides real-world context
for HERA, but additional granular operational data is needed to validate
forecasting and redistribution performance.

**Data status:** Research-derived aggregate reference data; not raw daily
hospital records.
