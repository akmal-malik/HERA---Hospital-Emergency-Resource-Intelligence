# HERA — System Architecture

## 1. Introduction

HERA (Hospital Emergency & Resource Intelligence Platform) is a modular software prototype designed to explore blood-bank inventory intelligence, demand forecasting, expiry-risk monitoring, and resource optimization.

The system combines four primary layers:

1. Presentation Layer — Streamlit
2. Application and Analytics Layer — Python
3. Inventory Processing Layer — C++17
4. Persistence Layer — MySQL

The architecture separates analytical workloads from inventory-management operations while using a shared database for operational data.

---

## 2. High-Level Architecture

```text
                  HERA PLATFORM
                       |
              Streamlit Dashboard
                       |
              Application Layer
                       |
          +------------+------------+
          |                         |
     Python Services           C++ Engine
          |                         |
   +------+------+           +------+------+
   |             |           |             |
Forecasting  Analytics      FEFO       Inventory
   |             |        Selection    Operations
   |             |           |             |
   +-------------+-----------+-------------+
                       |
                 MySQL Database
                       |
          Operational and Historical Data
```

The Streamlit dashboard provides the user interface. Python handles analytics and forecasting, while the C++ engine implements inventory selection and operational workflows. MySQL stores structured application data.

---

## 3. Technology Responsibilities

| Technology | Responsibility |
|---|---|
| C++17 | Inventory operations, FEFO selection, allocation and transaction workflows |
| Python | Data processing, analytics, forecasting and optimization |
| MySQL | Structured operational and historical data storage |
| Streamlit | Interactive dashboard and application interface |
| Pandas and NumPy | Data manipulation and numerical processing |
| Scikit-learn and XGBoost | Forecasting model experiments |
| Plotly and Matplotlib | Data visualization |
| CMake | C++ project configuration and build management |

---

## 4. Presentation Layer — Streamlit

The presentation layer is implemented using Streamlit.

Application entry point:

```bash
streamlit run dashboard/app/Home.py
```

The dashboard is organized into pages covering:

- System overview
- Blood inventory
- C++ engine and FEFO
- Administration
- Demand forecasting
- Blood intelligence
- Shortage and expiry risk
- Recommendations and redistribution
- Data experiments

The dashboard uses reusable utilities, including:

`dashboard/app/utils/data_loader.py`

This module centralizes project-root resolution, CSV path registration, data loading, and source availability checks.

---

## 5. Python Analytics Layer

The Python layer is responsible for analytical and data-oriented operations.

### 5.1 Data Processing

Location: `python/data/`

Responsibilities include:

- Dataset generation
- Data preprocessing
- Dataset validation
- Processed data preparation

### 5.2 Database Connectivity

Location: `python/database/`

The database connection module uses:

- `mysql-connector-python`
- `python-dotenv`

Database settings are loaded from `config/.env`.

### 5.3 Forecasting

Location: `python/forecasting/`

The forecasting experiments include:

- Naive baseline
- Moving average
- Exponential smoothing
- Random Forest
- XGBoost
- Model comparison
- Rolling monthly validation

Forecasting approaches are evaluated using error metrics such as MAE, RMSE, and MAPE.

### 5.4 Optimization

Location: `python/optimization/`

The optimization layer explores:

- Inventory replenishment
- Shortage and surplus identification
- Inter-hospital redistribution
- Allocation validation

### 5.5 Analysis

Location: `python/analysis/`

This directory contains exploratory data analysis, forecasting diagnostics, demand-spike analysis, operational-risk analysis, and redistribution experiments.

---

## 6. C++ Inventory Processing Layer

Location: `cpp/blood_bank/`

The C++ component implements the inventory-management engine.

It uses:

- C++17
- MySQL Connector/C++ X DevAPI
- OpenSSL
- CMake
- Standard C++ data structures
- Thread support for the concurrency test executable

### 6.1 Core Components

| Component | Responsibility |
|---|---|
| `BloodUnit` | Represents a blood inventory unit |
| `BloodBankManager` | Manages inventory operations |
| `BloodBankRepository` | Handles database-backed inventory operations |
| `DatabaseManager` | Manages MySQL X DevAPI sessions |

### 6.2 FEFO Selection

FEFO stands for First-Expiry-First-Out.

The selection workflow prioritizes eligible inventory with the earliest expiry date.

Conceptually:

1. Retrieve eligible inventory for the requested hospital and blood group.
2. Exclude expired or otherwise ineligible units.
3. Order eligible units by expiry date.
4. Select inventory according to FEFO priority.
5. Apply allocation and reservation safeguards.

The implementation uses priority queues and inventory tracking structures to support selection and prevent duplicate allocation.

### 6.3 Transaction Workflows

The C++ source includes workflows and test executables for:

- Inventory allocation
- Duplicate allocation prevention
- Expired-unit exclusion
- Reservation handling
- Transfusion completion
- Concurrent reservation scenarios
- Inventory safety checks

These are software-level safeguards and do not constitute clinical validation.

---

## 7. MySQL Persistence Layer

Location: `sql/`

MySQL provides structured storage for the application.

The database initialization scripts are executed in the following order:

1. `01_create_database.sql`
2. `02_create_tables.sql`
3. `03_seed_reference_data.sql`

### 7.1 Core Tables

| Table | Purpose |
|---|---|
| `hospitals` | Hospital reference records |
| `blood_groups` | Blood-group reference records |
| `blood_units` | Blood inventory units |
| `blood_transactions` | Inventory transaction history |
| `inventory_snapshots` | Historical inventory snapshots |
| `demand_history` | Historical demand records |
| `inter_hospital_transfers` | Hospital transfer records |
| `forecasts` | Forecast outputs |
| `inventory_recommendations` | Replenishment recommendations |
| `redistribution_recommendations` | Redistribution recommendations |

The schema uses primary keys, foreign keys, indexes, and uniqueness constraints to structure relationships and support data integrity.

### 7.2 Database Connectivity

The project uses two MySQL connectivity approaches:

- Python: MySQL Connector/Python using the classic MySQL protocol.
- C++: MySQL Connector/C++ X DevAPI using the MySQL X Protocol.

The connection settings are documented in `.env.example`.

The actual ports depend on the MySQL server configuration. Common defaults are 3306 for the classic protocol and 33060 for X Protocol.

---

## 8. Data Flow

HERA has two major data paths.

### 8.1 Analytics Data Flow

```text
Synthetic / Research Datasets
             |
       Python Processing
             |
     Forecasting & Analysis
             |
       Experiment Outputs
             |
      CSV / Model Metrics
             |
      Streamlit Dashboard
```

The dashboard loads several precomputed CSV outputs directly from the repository.

This allows analytics pages to display experiment results without requiring every analysis script to run when the dashboard starts.

### 8.2 Inventory Data Flow

```text
       Streamlit Interface
               |
        C++ Inventory Engine
               |
       MySQL X DevAPI Session
               |
         MySQL Database
               |
       Inventory Operations
               |
       Results / Audit Records
```

The C++ engine performs database-backed inventory operations. The exact workflow depends on the executable or dashboard page being used.

---

## 9. Configuration and Security

Configuration is supplied through environment variables.

The repository includes `.env.example` as a template.

The actual `config/.env` file must remain private and must not be committed.

Important deployment considerations include:

- Keep database credentials outside source control.
- Use dedicated database credentials with minimum required privileges.
- Separate test and demonstration databases.
- Restrict destructive administrative operations.
- Avoid exposing real patient or donor information.
- Use synthetic data for public demonstrations.
- Apply authentication and access controls before public deployment.

---

## 10. Testing and Validation

The C++ project defines separate executables for inventory and transaction scenarios.

Python also includes dataset validation and optimization validation scripts.

Testing should be performed against a dedicated test database rather than a production or demonstration database containing important records.

A successful build alone does not establish that all database workflows or concurrent operations are correct.

The documented experiment results should be interpreted within their stated synthetic-data assumptions and validation periods.

---

## 11. Design Considerations

The architecture follows several design principles:

- Separation of presentation, analytics, inventory processing, and persistence.
- Reusable Python data-loading utilities.
- Dedicated C++ classes for inventory and database responsibilities.
- Relational database constraints for structured records.
- Separate analytics outputs for reproducible experiments.
- Explicit configuration through environment variables.

---

## 12. Current Limitations

HERA is an academic and experimental prototype.

Current limitations include:

- Synthetic operational data rather than live hospital feeds.
- Experimental forecasting and optimization assumptions.
- No established clinical validation.
- Local development-oriented CMake dependency paths.
- Deployment security and access-control requirements remain to be addressed.
- Database-backed functionality requires a configured MySQL server.

The system should not be used to make real clinical or transfusion decisions.

---

## 13. Future Architecture Improvements

Potential improvements include:

- Cross-platform CMake dependency discovery.
- Automated integration and concurrency testing.
- Stronger API and service boundaries.
- Role-based access control.
- Centralized logging and monitoring.
- Secure cloud deployment with persistent database storage.
- Improved model evaluation and reproducibility.
- Validation with appropriately governed operational datasets and qualified domain experts.

---

## 14. Summary

HERA brings together C++ inventory processing, Python analytics, MySQL persistence, and Streamlit visualization in one modular platform.

Its primary engineering focus is the integration of inventory-management logic with data-driven forecasting and resource-optimization experiments.
