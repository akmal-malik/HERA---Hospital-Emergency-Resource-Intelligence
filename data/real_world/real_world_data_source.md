# HERA Real-World Data Candidate — India Blood Demand and Supply Study

## Source
Mammen JJ et al. (2022), *The clinical demand and supply of blood in India: A National level estimation study*, PLOS ONE 17(4): e0265951.

- Article: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0265951
- DOI: https://doi.org/10.1371/journal.pone.0265951
- License: CC0 public-domain dedication, as stated by the article.
- Data availability: all relevant data are within the manuscript.

## Included files
- `india_blood_demand_supply_by_component.csv`: national annual demand by blood component, supply as percentage of demand, utilization as percentage of supply.
- `india_blood_demand_by_specialty.csv`: rounded annual demand estimates by clinical specialty.
- `india_blood_study_summary.csv`: selected sample and national summary figures.

## Critical limitation
These CSVs are curated transcriptions of aggregate values reported in the publication. They are **not raw facility-level records and not a daily time series**. The study is cross-sectional and reports annual demand/supply/utilization from 251 public and private facilities in five Indian states; national figures were extrapolated from the sample.

These files are suitable for descriptive analysis and real-world domain context. They are not sufficient on their own to train or fairly evaluate HERA's daily forecasting models or blood-group-specific redistribution. The paper does not provide daily hospital × blood-group observations, expiry dates, or inter-hospital transfer records in the published data represented here.

No daily observations or missing fields have been fabricated.

## Suggested placement
Copy the CSVs to `HERA/data/real_world/` and this document to `HERA/docs/real_world_data_source.md`. Keep them separate from synthetic and processed data.
