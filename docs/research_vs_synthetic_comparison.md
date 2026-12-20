# HERA — Research vs Synthetic Data Comparison

## 1. Purpose

This report compares two different types of evidence used in HERA:

- A synthetic daily operational dataset created for the HERA prototype.
- Curated aggregate figures from published research on blood demand and
  supply in India.

The purpose is to assess what each source contributes. This is not a
statistical validation of the synthetic data against national observations.

## 2. Data sources and granularity

### Synthetic operational data

- File: `data/synthetic/blood_bank_history_2025.csv`
- Records: 14,600
- Dates: 2025-01-01 to 2025-12-31
- Hospitals represented: 5
- Blood groups represented: 8
- Granularity: daily hospital × blood-group records.
- Status: simulated data generated for HERA.

### Published research data

- Study: Mammen JJ et al. (2022), *The clinical demand and supply of blood
  in India: A National level estimation study*.
- Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0265951
- Curated files: component demand/supply and specialty demand CSVs.
- Granularity: published aggregate estimates and rounded percentages.
- Status: research-derived reference data, not raw facility-level daily data.

## 3. Synthetic operational summary

| metric | value | unit |
| --- | --- | --- |
| Records | 14600 | rows |
| Unique hospitals | 5 | hospitals |
| Unique blood groups | 8 | groups |
| Unique dates | 365 | days |
| First date | 2025-01-01 | date |
| Last date | 2025-12-31 | date |
| Total requested | 64657 | units |
| Total transfused | 64287 | units |
| Total unfulfilled demand | 370 | units |
| Total expired | 2585 | units |
| Total emergency requests | 5202 | requests |
| Total transferred in | 155 | units |
| Total transferred out | 155 | units |
| Transfused / requested | 99.43 | % |
| Unfulfilled / requested | 0.57 | % |
| Expired / transfused | 4.02 | % |

### Operational observations

- Total synthetic requests: 64,657 units.
- Total synthetic unfulfilled demand: 370 units.
- Blood group with the largest synthetic requested volume:
  O+ (15,528 units).
- Blood group with the largest synthetic unfulfilled volume:
  B-
  (108 units).
- Hospital with the largest synthetic unfulfilled volume:
  hospital 3
  (133 units).

These are properties of the simulation, not measured results from real hospitals.

### Request accounting check

The aggregate difference between requested units and the sum of transfused
and unfulfilled units is 0.

A zero result means the aggregate totals balance under this identity.
A non-zero result requires investigating the simulation's definitions and
accounting before relying on the rates.

## 4. Published research findings

### Blood components

| component | reported_national_demand_million_units | reported_supply_as_percent_of_demand | reported_utilization_as_percent_of_supply |
| --- | --- | --- | --- |
| Whole blood | 6.35 | 92.6 | 98.7 |
| Red cell concentrates | 6.61 | 91.7 | 99.2 |
| Plasma | 2.21 | 86.0 | 96.8 |
| Platelets | 2.0 | 77.5 | 97.6 |
| Cryoprecipitate | 0.22 | 92.1 | 94.6 |

- Highest reported annual component demand:
  Red cell concentrates at
  6.61
  million units.
- Lowest reported supply-to-demand percentage:
  Platelets at
  77.5%.

### Demand by specialty

| specialty | reported_national_demand_million_units | reported_share_of_total_demand_percent |
| --- | --- | --- |
| Medicine | 6.0 | 41.2 |
| Surgery | 4.1 | 27.9 |
| Obstetrics and gynecology | 3.3 | 22.4 |
| Pediatrics | 1.2 | 8.5 |

The largest reported specialty share is Medicine,
at 41.2%.

## 5. What can and cannot be compared?

| Topic | What we can say | What we cannot conclude |
|---|---|---|
| Demand | Both sources describe blood demand in different contexts. | Synthetic annual request totals do not validate national demand estimates. |
| Blood categories | Research includes blood components; simulation includes blood groups. | A blood group such as O+ is not the same category as a component such as platelets. |
| Supply | Research reports supply relative to demand. | Synthetic units received cannot establish real-world national supply coverage. |
| Utilization | The paper reports utilization as a percentage of supply. | Synthetic transfusions are not an independent measurement of real-world utilization. |
| Shortages | Synthetic unfulfilled requests can test prototype shortage logic. | Simulated shortages do not establish actual hospital shortage rates. |
| Expiry | Synthetic expiry values allow testing inventory and wastage analysis. | These values do not validate real-world expiry rates. |
| Forecasting | The simulation supports controlled forecasting experiments. | Annual aggregate research figures cannot evaluate daily forecast accuracy. |
| Redistribution | The simulation supports testing allocation constraints. | The paper's aggregate figures do not validate specific hospital-to-hospital transfers. |

## 6. Interpretation for HERA

The published study gives HERA real-world context for the importance of
blood demand, supply coverage and utilization. The synthetic dataset provides
the daily structure required to prototype forecasting and inventory
optimization workflows.

The two sources are complementary, but they are not interchangeable.
Research-derived estimates can help frame the problem; the simulation can
help test code and controlled scenarios. Neither, by itself, demonstrates
that HERA is clinically validated or ready for operational hospital use.

## 7. Data required for stronger validation

Future validation would benefit from de-identified operational data containing
daily dates, hospital identifiers, blood component and blood group, requests,
fulfilled and unfulfilled demand, inventory levels, expiry dates, and transfers.
The definitions and measurement periods would need to be documented and
consistent.

## 8. Conclusion

HERA now separates published aggregate research from simulated daily
operations and documents the limits of comparison. This is an important
data-governance and analytical step. Further validation requires granular,
reliable operational data rather than treating simulation outputs as real-world
evidence.
