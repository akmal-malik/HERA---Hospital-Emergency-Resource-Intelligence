# HERA — Hospital Emergency & Resource Intelligence Platform

**An integrated blood-bank intelligence and resource optimization platform built with C++17, Python, MySQL, and Streamlit.**

HERA is an academic research prototype that explores how software engineering, data analytics, and machine learning can support blood-bank inventory management and resource planning.

It combines a C++ inventory engine, Python-based analytics and forecasting, a relational MySQL database, and an interactive Streamlit dashboard.

> **Project status:** Academic / research prototype. Uses synthetic operational data and experimental analytical models. Not intended for clinical use or real-world medical decision-making.

---

## Project Highlights

- **Inventory Intelligence:** Hospital-wise blood inventory monitoring and expiry analysis.
- **C++ FEFO Engine:** Expiry-aware inventory selection and transactional allocation workflows.
- **Demand Forecasting:** Evaluation of statistical and machine-learning forecasting approaches.
- **Operational Risk Analysis:** Shortage identification, expiry risk assessment, and forecast error analysis.
- **Resource Optimization:** Experimental replenishment and inter-hospital redistribution recommendations.
- **Interactive Analytics:** Multi-page Streamlit dashboard integrating operational and analytical insights.

## Platform Preview

![HERA Home Dashboard](HERA-Image/Home/Home.jpg)

*HERA's interactive dashboard provides an overview of inventory, demand, forecasting performance, and operational risk.*

---

## Table of Contents

- [Project Highlights](#project-highlights)
- [Platform Preview](#platform-preview)
- [Project Overview](#project-overview)
- [Platform Screenshots](#platform-screenshots)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Research and Analytics](#research-and-analytics)
- [Forecasting Results](#forecasting-results)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Running the C++ Engine](#running-the-c-engine)
- [Database Configuration](#database-configuration)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Documentation](#documentation)
- [Author](#author)

---

## Project Overview

Blood-bank operations involve managing perishable inventory, responding to changing demand, monitoring expiry risk, and coordinating resources across hospitals.

HERA explores how software engineering, data analytics, and forecasting techniques can support these operational challenges.

The project is organized around four major components:

1. **C++ Inventory Engine:** Handles inventory operations, FEFO selection, allocation safety, reservations, and transfusion workflows.
2. **Python Analytics Layer:** Processes historical data, performs exploratory analysis, evaluates forecasting models, and generates optimization recommendations.
3. **MySQL Database:** Stores hospitals, blood groups, blood units, inventory snapshots, demand history, and operational records.
4. **Streamlit Dashboard:** Provides interactive pages for inventory intelligence, forecasting, risk analysis, and recommendations.


## Platform Screenshots

The following screenshots showcase the main interfaces of HERA, including inventory monitoring, administrative database views, and demand forecasting.



### 1. Home Dashboard

![HERA Home Dashboard](HERA-Image/Home/Home.jpg)

![HERA Home Dashboard — Alternative View](HERA-Image/Home/Home-1.jpg)

### 2. Blood Inventory

![Blood Inventory — Overview](HERA-Image/Blood-Inventory/Blood-3.png)

![Blood Inventory — View 2](HERA-Image/Blood-Inventory/Boold-1.jpeg)

![Blood Inventory — View 3](HERA-Image/Blood-Inventory/Blood-2.jpeg)

### 3. Admin Panel

![HERA Admin Panel](HERA-Image/Admin/Admin-1.png)

### 4. Demand Forecasting

![Demand Forecasting — Overview](HERA-Image/Demand_forecasting/Demand-1.png)

![Demand Forecasting — View 2](HERA-Image/Demand_forecasting/Demand-2.png)

![Demand Forecasting — View 3](HERA-Image/Demand_forecasting/Demand-3.png)

---

## Key Features

### 1. Blood Inventory Management
- Hospital-wise inventory monitoring.
- Blood-group-level stock visibility.
- Inventory status tracking.
- Expiry monitoring and stock coverage analysis.

### 2. C++ FEFO Allocation Engine
- First-Expiry-First-Out inventory selection.
- Expired-unit exclusion.
- Priority-queue-based inventory handling.
- Duplicate allocation protection.
- Transaction-oriented reservation and transfusion workflows.

### 3. Demand Forecasting
- Naive baseline forecasting.
- Moving-average forecasting.
- Exponential smoothing.
- Random Forest.
- XGBoost.
- Chronological validation and model comparison.

### 4. Shortage and Expiry Risk Analysis
- Hospital-level shortage analysis.
- Blood-group-level expiry analysis.
- Forecast error analysis.
- Operational risk segmentation.
- Identification of underforecasting cases.

### 5. Resource Optimization
- Replenishment recommendations.
- Safety-stock and emergency-buffer assumptions.
- Surplus and shortage identification.
- Inter-hospital redistribution experiments.
- Prevention of repeated allocation of the same surplus capacity.

### 6. Interactive Dashboard

The Streamlit application includes:

- System Overview
- Blood Inventory
- C++ Engine & FEFO
- Admin Panel
- Demand Forecasting
- Blood Intelligence
- Shortage & Expiry Risk
- Recommendations & Redistribution
- Data Experiments

---

## Technology Stack

| Component | Technologies |
|---|---|
| Dashboard | Streamlit |
| Programming | C++17, Python |
| Database | MySQL |
| C++ Database Connectivity | MySQL Connector/C++ X DevAPI |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, XGBoost |
| Visualization | Plotly, Matplotlib |
| Build System | CMake |
| Configuration | Python Dotenv |

## System Architecture

```text
                  HERA PLATFORM
                        |
          +-------------+-------------+
          |                           |
     Streamlit UI                 MySQL Database
          |                           |
          +-------------+-------------+
                        |
             Application Data Layer
                        |
          +-------------+-------------+
          |                           |
     Python Layer                C++ Engine
          |                           |
   +------+------+             +------+------+
   |             |             |             |
Forecasting  Analytics       FEFO         Inventory
   |             |          Selection     Management
   |             |             |             |
   +-------------+-------------+-------------+
                        |
              Intelligence & Optimization
                        |
           Shortage / Expiry / Replenishment
                 / Redistribution
```

The architecture separates analytical processing from inventory operations while allowing both components to work with the MySQL data layer.

## Research and Analytics

HERA includes exploratory data analysis and experimental research using synthetic blood-bank datasets.

### Exploratory Data Analysis

#### Demand Distribution

**Blood-group demand**

![Blood Group Demand](dashboard/eda/01_blood_group_demand.png)

**Hospital demand**

![Hospital Demand](dashboard/eda/02_hospital_demand.png)

#### Operational Risk & Inventory Analysis

**Shortage rate by blood group**

![Shortage Rate](dashboard/eda/03_shortage_rate_by_blood_group.png)

**Emergency demand by hospital**

![Emergency Demand](dashboard/eda/04_emergency_demand_by_hospital.png)

**Stock coverage by hospital**

![Stock Coverage](dashboard/eda/05_stock_coverage_by_hospital.png)

**Expiry by blood group**

![Expiry Analysis](dashboard/eda/06_expiry_by_blood_group.png)

#### Demand Trends

**Weekly demand pattern**

![Weekly Demand](dashboard/eda/07_weekly_demand_pattern.png)

**Monthly demand**

![Monthly Demand](dashboard/eda/08_monthly_demand.png)

**Shortage versus expiry**

![Shortage vs Expiry](dashboard/eda/09_shortage_vs_expiry.png)

**Demand over time**

![Demand Over Time](dashboard/eda/10_demand_over_time.png)

Additional experiments and analysis reports are available in the `dashboard/` and `docs/` directories.

## Forecasting Results

In the documented Day 4 experiment, five forecasting approaches were evaluated on a 30-day test period.

| Model | MAE | RMSE | MAPE |
|---|---:|---:|---:|
| Naive Baseline | 2.4825 | 3.4913 | 78.97% |
| 7-Day Moving Average | **1.8770** | **2.5881** | **56.62%** |
| Exponential Smoothing | 1.9122 | 2.6426 | 57.68% |
| Random Forest | 2.0119 | 2.5955 | 70.32% |
| XGBoost | 2.0672 | 2.6581 | 73.65% |

The 7-day moving average achieved the lowest MAE and RMSE among these evaluated approaches.

These results are specific to the documented experiment and synthetic dataset. They should not be interpreted as evidence of clinical forecasting performance.

See `HERA_Day_4_Forecasting_Optimization_Report.docx` and the forecasting experiment documentation for further details.

---

## Project Structure

```text
HERA/
│
├── cpp/
│   └── blood_bank/
│       ├── include/
│       ├── src/
│       ├── tests/
│       └── CMakeLists.txt
│
├── dashboard/
│   ├── app/
│   │   ├── Home.py
│   │   ├── pages/
│   │   └── utils/
│   ├── eda/
│   ├── forecasting_comparison/
│   ├── real_world/
│   ├── day8_inventory_experiment/
│   ├── day12_spike_model_comparison/
│   ├── day13_hybrid_forecasting/
│   ├── day14_validation/
│   ├── day15_operational_risk/
│   ├── delayed_delivery_experiment/
│   ├── demand_spike_analysis/
│   ├── forecast_error_analysis/
│   ├── replenishment_policy_experiment/
│   ├── rolling_monthly_validation/
│   ├── transfer_divergence_diagnostic/
│   ├── transfer_impact_breakdown/
│   ├── transfer_policy_experiment/
│   ├── transfer_threshold_multiseed/
│   └── transfer_threshold_sensitivity/
│
├── data/
│   ├── raw/
│   ├── processed/
│   ├── synthetic/
│   └── real_world/
│
├── docs/
│   └── *.md
│
├── models/
│
├── python/
│   ├── analysis/
│   ├── data/
│   ├── database/
│   ├── forecasting/
│   ├── optimization/
│   ├── services/
│   ├── utils/
│   └── visualization/
│
├── sql/
│   ├── 01_create_database.sql
│   ├── 02_create_tables.sql
│   └── 03_seed_reference_data.sql
│
├── tests/
├── config/
├── HERA-Image/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10 or later (use a compatible version for the pinned dependencies).
- MySQL Server with X Protocol enabled for the C++ engine.
- C++17-compatible compiler.
- CMake 3.16 or later.
- OpenSSL 3.
- MySQL Connector/C++.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/akmal-malik/HERA---Hospital-Emergency-Resource-Intelligence.git HERA
cd HERA
```

### 2. Create a Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example config/.env
```

Edit `config/.env` and provide your own MySQL connection details.

Never commit your actual `.env` file or database credentials.

### 5. Initialize the Database

Run the SQL scripts in this order:

```bash
mysql -u YOUR_USERNAME -p < sql/01_create_database.sql

mysql -u YOUR_USERNAME -p hera < sql/02_create_tables.sql

mysql -u YOUR_USERNAME -p hera < sql/03_seed_reference_data.sql
```

Replace `YOUR_USERNAME` with your MySQL username.

The seed script creates synthetic hospital reference records and blood-group reference data.

Several analytics and forecasting pages use CSV files stored in the repository and can be explored without a database connection. Some inventory and administration pages connect to a separate `hera_test` database. The three setup scripts above initialize `hera`, not `hera_test`, so those database-backed pages require separate test-database configuration.

### 6. Launch the Streamlit Dashboard

From the project root:

```bash
streamlit run dashboard/app/Home.py
```

Streamlit will display the local application URL in your terminal.

---

## Running the C++ Engine

The C++ engine uses MySQL Connector/C++ X DevAPI.

On macOS with Homebrew, install the required dependencies:

```bash
brew install cmake openssl@3 mysql-connector-c++
```

Configure and build:

```bash
cmake -S cpp/blood_bank -B cpp/blood_bank/build

cmake --build cpp/blood_bank/build -j
```

The CMake configuration currently uses Homebrew's default Apple Silicon OpenSSL path. Other operating systems or Homebrew installations may require path adjustments.

The project defines separate executables for:

- `hera_blood_bank`
- `fefo_selection`
- `duplicate_allocation_test`
- `expired_allocation_test`
- `reservation_test`
- `reservation_concurrency_test`
- `transfusion_test`
- `inventory_safety_test`
- `inventory_cli`

For example, after building:

```bash
./cpp/blood_bank/build/fefo_selection
```

Ensure your environment variables are configured and the MySQL X Protocol endpoint is accessible before running database-backed executables.

---

## Database Configuration

The `.env.example` file documents the required variables:

| Variable | Purpose |
|---|---|
| `HERA_DB_HOST` | MySQL server hostname |
| `HERA_DB_PORT` | C++ MySQL X Protocol port |
| `HERA_DB_USER` | MySQL username |
| `HERA_DB_PASSWORD` | MySQL password |
| `HERA_DB_NAME` | Database name |
| `HERA_DB_PYTHON_PORT` | Python MySQL connection port |

Typical local defaults are `33060` for MySQL X Protocol and `3306` for the classic MySQL protocol. Your server configuration may differ.

---

## Limitations

HERA is an experimental academic prototype, not a production hospital information system.

- The operational datasets are synthetic and do not represent actual patient or hospital records.
- Publicly sourced aggregate research data is maintained separately from synthetic operational datasets.
- Forecasting performance depends on the dataset, validation period, and assumptions used.
- Safety-stock and emergency-buffer values are experimental assumptions.
- The prototype does not establish clinical suitability or validate medical decisions.
- Production deployment would require security controls, access management, auditability, data governance, reliability testing, and validation with qualified domain experts.
- Database-backed workflows require a correctly configured MySQL environment.

## Future Improvements

- Develop a secure, interactive cloud-hosted demonstration environment.
- Improve authentication and role-based access control.
- Expand automated C++ and Python test coverage.
- Improve cross-platform CMake configuration.
- Add more forecasting and optimization experiments.
- Introduce production-grade monitoring and audit capabilities.
- Evaluate the system with appropriately governed real-world operational data.

---

## Documentation

Additional project documentation is available in:

- `HERA_CODE_MAP.md` — codebase navigation.
- `HERA_PORTFOLIO_INVENTORY.md` — project inventory.
- `HERA_Day_1_Project_Specification.docx` — initial project specification.
- `HERA_Day_4_Forecasting_Optimization_Report.docx` — forecasting and optimization report.
- `docs/` — research, validation, and experiment documentation.

---

## Author

**HERA — Hospital Emergency & Resource Intelligence Platform**

Developed as an academic software engineering and data science project, integrating C++, Python, MySQL, machine learning, and interactive analytics.
