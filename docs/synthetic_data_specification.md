
# HERA ◆ — Synthetic Blood Bank Dataset Specification

**Version:** 1.0
**Module:** Blood Bank Intelligence & Resource Optimization
**Dataset type:** Research-informed synthetic operational data
**Status:** Design specification — not yet generated

## 1. Objective

Generate a reproducible, internally consistent historical dataset representing daily blood-bank operations across five fictional hospitals.

The dataset will support:
- Exploratory data analysis
- Blood-demand forecasting
- Inventory optimization
- Shortage and wastage analysis
- Emergency-demand analysis
- Inter-hospital redistribution recommendations

All generated records are synthetic. They do not represent actual hospital operations, patient records, or validated clinical demand estimates.

## 2. Dataset Dimensions

| Parameter | Value |
|---|---|
| Start date | 2025-01-01 |
| End date | 2025-12-31 |
| Duration | 365 days |
| Hospitals | 5 |
| Blood groups | 8 |
| Granularity | Hospital × blood group × day |
| Expected records | 365 × 5 × 8 = 14,600 |
| Random seed | 42 |

One record represents the daily activity of one blood group at one hospital.

## 3. Hospital Profiles

| Hospital ID | Hospital Type | Demand Multiplier | Emergency Spike Probability |
|---|---|---:|---:|
| 1 | TERTIARY | 1.40 | 0.06 |
| 2 | GENERAL | 1.10 | 0.04 |
| 3 | TRAUMA | 1.30 | 0.12 |
| 4 | MATERNITY | 1.00 | 0.07 |
| 5 | COMMUNITY | 0.60 | 0.02 |

Hospital IDs correspond to the reference hospitals in HERA_DB.

These multipliers and probabilities are illustrative simulation assumptions, not measured hospital statistics.

## 4. Blood Group Demand Factors

| Blood Group | Demand Factor |
|---|---:|
| O+ | 1.25 |
| A+ | 1.15 |
| B+ | 1.00 |
| AB+ | 0.55 |
| O- | 0.35 |
| A- | 0.30 |
| B- | 0.25 |
| AB- | 0.15 |

These factors control relative simulated demand.

They must not be interpreted as population blood-group frequencies or clinical transfusion requirements.

The first simulation models demand for matching blood groups without implementing donor–recipient compatibility or component-specific substitution.

## 5. Baseline Demand Model

Initial base demand:

BASE_DAILY_DEMAND = 6 units

For hospital h, blood group g, and date t:

ExpectedDemand(h,g,t) =
    BASE_DAILY_DEMAND
    × HospitalMultiplier(h)
    × BloodGroupFactor(g)
    × WeeklyFactor(t)
    × SeasonalFactor(t)

### Weekly factors

| Day | Factor |
|---|---:|
| Monday | 1.08 |
| Tuesday | 1.05 |
| Wednesday | 1.03 |
| Thursday | 1.02 |
| Friday | 1.08 |
| Saturday | 0.92 |
| Sunday | 0.85 |

These are configurable assumptions.

### Seasonal factors

SeasonalFactor(t) =
    1 + 0.10 × sin(2π × day_of_year / 365)

This introduces a modest, illustrative annual cycle.

It is not a clinically established seasonal pattern.

## 6. Daily Demand Generation

Daily demand is generated using a Poisson distribution:

RegularDemand(h,g,t) ~ Poisson(ExpectedDemand(h,g,t))

The Poisson distribution produces nonnegative integer counts.

Random generation must use a fixed seed for reproducibility.

### Emergency spikes

For each hospital-day:

EmergencyEvent(h,t) ~ Bernoulli(EmergencyProbability(h))

If an emergency event occurs, an additional demand shock is generated.

The shock should be distributed across blood groups according to documented simulation rules.

EmergencyRequests must be nonnegative and represent the emergency portion of total requested demand.

TotalRequestedDemand =
    RegularDemand + EmergencyShockDemand

EmergencyRequests ≤ TotalRequestedDemand

Important: emergency requests are already included in total demand and must not be added again when calculating fulfilled demand.

## 7. Inventory Simulation

For each hospital and blood group:

ClosingStock =
    OpeningStock
    + UnitsReceived
    + UnitsTransferredIn
    - UnitsTransfused
    - UnitsExpired
    - UnitsTransferredOut

### Example

Opening stock:       38
Received:             6
Transferred in:       2
Transfused:          11
Expired:              0
Transferred out:      0

Closing stock:

38 + 6 + 2 - 11 - 0 - 0 = 35

### Continuity rule

OpeningStock(t+1) = ClosingStock(t)

This must hold for every consecutive date within each hospital–blood-group series.

## 8. Demand Fulfillment and Shortages

Demand and transfusions are separate concepts.

Requested demand may exceed available inventory.

AvailableSupply =
    OpeningStock
    + UnitsReceived
    + UnitsTransferredIn
    - UnitsExpired
    - UnitsTransferredOut

UnitsTransfused =
    min(TotalRequestedDemand, AvailableSupply)

UnfulfilledDemand =
    TotalRequestedDemand - UnitsTransfused

Constraints:

- UnitsTransfused ≥ 0
- UnfulfilledDemand ≥ 0
- UnitsTransfused ≤ TotalRequestedDemand
- ClosingStock ≥ 0

Requested demand and unfulfilled demand should be retained in the generated dataset or a linked demand-history table.

Otherwise, a forecasting model trained only on transfusions could underestimate true demand during shortages.

## 9. Stock Replenishment

Initial target stock:

TargetStock(h,g) =
    ceil(ExpectedBaselineDailyDemand(h,g) × CoverageDays)

Initial coverage target:

CoverageDays = 7

ReorderPoint(h,g) =
    ceil(ExpectedBaselineDailyDemand(h,g) × LeadTimeDays)

Initial lead time:

LeadTimeDays = 2

If projected inventory falls below the reorder point, the simulator may place a replenishment order.

Replenishment should consider:
- Available stock
- Expected consumption
- Outstanding orders
- Lead time
- Target stock
- Supplier constraints

For the first version, these are simplified operational rules.

The generator must document whether receipts occur immediately or after simulated lead time.

## 10. Expiry and Wastage

Blood units are perishable.

For the initial simulation, expiry is represented as an aggregate daily quantity.

Expiry risk may depend on:
- Excess inventory
- Demand rate
- Inventory age
- Replenishment volume

However, a direct formula such as:

UnitsExpired = Stock × RandomExpiryRate

does not accurately track individual expiry dates.

A more realistic future implementation should use dated inventory batches and FEFO consumption.

Initial expiry values will therefore be explicitly labeled approximations unless batch-level aging is implemented.

Constraints:

- UnitsExpired ≥ 0
- UnitsExpired cannot exceed stock eligible to expire
- Expired units cannot be transfused or transferred

## 11. Inter-Hospital Transfers

A transfer moves inventory from one hospital to another.

Example:

Source: H005
Destination: H003
Blood group: O+
Quantity: 5

For the same transfer:

Source.UnitsTransferredOut += 5

Destination.UnitsTransferredIn += 5

Network conservation:

TotalTransferredOut = TotalTransferredIn

For version 1, transfers are assumed to complete within the same simulation day.

Transfers must not create blood units or produce negative source inventory.

Historical simulated transfers are distinct from future HERA-generated redistribution recommendations.

## 12. Primary Dataset Schema

| Column | Type | Description |
|---|---|---|
| date | DATE | Observation date |
| hospital_id | INTEGER | Hospital identifier |
| hospital_type | STRING | Hospital category |
| blood_group | STRING | ABO/Rh blood group |
| opening_stock | INTEGER | Beginning inventory |
| units_received | INTEGER | New units received |
| units_requested | INTEGER | Total requested demand |
| units_transfused | INTEGER | Fulfilled demand |
| unfulfilled_demand | INTEGER | Unmet requests |
| emergency_requests | INTEGER | Emergency portion of demand |
| units_expired | INTEGER | Expired inventory |
| units_transferred_in | INTEGER | Incoming transfers |
| units_transferred_out | INTEGER | Outgoing transfers |
| closing_stock | INTEGER | Ending inventory |

Primary key:

(date, hospital_id, blood_group)

The additional demand fields extend the original 12-column design so that requested demand can be distinguished from fulfilled transfusions.

## 13. Validation Rules

The validator must check:

1. Exactly 14,600 rows for the configured period.
2. No duplicate primary keys.
3. No missing required values.
4. Valid hospital IDs.
5. Valid blood groups.
6. Valid dates.
7. Nonnegative inventory quantities.
8. Correct inventory-balance equation.
9. Daily opening/closing stock continuity.
10. Units transfused do not exceed requested demand.
11. Unfulfilled demand equals requested minus fulfilled.
12. Emergency requests do not exceed total requests.
13. No impossible stock consumption.
14. Network-wide transfer conservation.
15. Reproducibility using the configured random seed.

Validation must fail with a useful error message when a constraint is violated.

## 14. Feature Engineering

Planned features:

- day_of_week
- month
- week_of_year
- rolling_7_day_demand
- rolling_30_day_demand
- demand_growth
- stock_coverage_days
- expiry_rate
- emergency_ratio

For forecasting, rolling features must use only information available before the prediction date.

Example:

Rolling7DayDemand(t) =
    mean(Demand(t-7), ..., Demand(t-1))

This prevents target leakage.

## 15. Output Files

Synthetic historical dataset:

data/synthetic/blood_bank_history_2025.csv

Validated/processed dataset:

data/processed/blood_bank_history_2025_processed.csv

Generation script:

python/data/generate_dataset.py

Validation script:

python/data/validate_dataset.py

Simulation configuration:

python/utils/config.py

## 16. Limitations

This dataset is a simulation.

It does not yet model:
- Patient-level transfusion decisions
- Actual clinical compatibility rules
- Different blood components and shelf lives
- Real hospital procurement contracts
- Blood-unit batch aging
- Real regional supply disruptions
- Clinically validated demand distributions

Forecasting results from this dataset demonstrate engineering and modeling capability, not verified performance in real hospitals.

## 17. Day 3 Completion Criteria

- [ ] Simulation configuration implemented
- [ ] Historical dataset generator implemented
- [ ] 14,600 records generated
- [ ] Requested and fulfilled demand distinguished
- [ ] Inventory balances validated
- [ ] Stock continuity validated
- [ ] Transfers conserved across hospitals
- [ ] Reproducibility confirmed
- [ ] Processed dataset created
- [ ] Dataset documentation finalized

## 18. Research Documentation

Maintain a separate source log for published evidence used to calibrate the simulation.

For every source, record:
- Paper/report title
- Authors or institution
- Publication year
- URL or DOI
- Population and hospital setting
- Blood component studied
- Relevant observed statistics
- Which HERA parameter it informs

Do not describe simulation parameters as empirically validated until they have been checked against appropriate published evidence.
