-- ============================================================
-- HERA ◆ DATABASE SCHEMA
-- Hospital Emergency & Resource Intelligence Platform
-- MySQL 5.7 Compatible
-- ============================================================

USE hera_test;


-- ============================================================
-- 1. HOSPITALS
-- ============================================================

CREATE TABLE IF NOT EXISTS hospitals (
    hospital_id INT AUTO_INCREMENT PRIMARY KEY,
    hospital_code VARCHAR(20) NOT NULL UNIQUE,
    hospital_name VARCHAR(150) NOT NULL,
    hospital_type VARCHAR(50) NOT NULL,
    city VARCHAR(100),
    state VARCHAR(100),
    contact_number VARCHAR(30),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);


-- ============================================================
-- 2. BLOOD GROUPS
-- ============================================================

CREATE TABLE IF NOT EXISTS blood_groups (
    blood_group_id INT AUTO_INCREMENT PRIMARY KEY,
    blood_group VARCHAR(5) NOT NULL UNIQUE,
    is_rare BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 3. BLOOD UNITS
-- ============================================================
-- Represents individual physical blood bags.

CREATE TABLE IF NOT EXISTS blood_units (
    unit_id VARCHAR(50) PRIMARY KEY,

    hospital_id INT NOT NULL,
    blood_group_id INT NOT NULL,

    blood_group VARCHAR(5) NOT NULL,

    collection_date DATE NOT NULL,
    expiry_date DATE NOT NULL,

    fridge_id VARCHAR(50),
    shelf_id VARCHAR(50),
    slot_number INT,

    status VARCHAR(30) NOT NULL DEFAULT 'AVAILABLE',

    donor_id VARCHAR(50),

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_blood_units_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_blood_units_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    INDEX idx_blood_units_hospital
        (hospital_id),

    INDEX idx_blood_units_blood_group
        (blood_group_id),

    INDEX idx_blood_units_expiry
        (expiry_date),

    INDEX idx_blood_units_status
        (status)
);


-- ============================================================
-- 4. BLOOD TRANSACTIONS
-- ============================================================
-- Tracks every operational movement of a blood unit.

CREATE TABLE IF NOT EXISTS blood_transactions (
    transaction_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    unit_id VARCHAR(50) NOT NULL,
    hospital_id INT NOT NULL,

    transaction_type VARCHAR(40) NOT NULL,

    quantity INT NOT NULL DEFAULT 1,

    transaction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    reference_id VARCHAR(100),

    notes TEXT,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transactions_unit
        FOREIGN KEY (unit_id)
        REFERENCES blood_units(unit_id),

    CONSTRAINT fk_transactions_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    INDEX idx_transactions_unit
        (unit_id),

    INDEX idx_transactions_hospital
        (hospital_id),

    INDEX idx_transactions_date
        (transaction_date),

    INDEX idx_transactions_type
        (transaction_type)
);


-- ============================================================
-- 5. INVENTORY SNAPSHOTS
-- ============================================================
-- Historical daily inventory state.
-- Used heavily by Python analytics and forecasting.

CREATE TABLE IF NOT EXISTS inventory_snapshots (
    snapshot_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    hospital_id INT NOT NULL,
    blood_group_id INT NOT NULL,

    snapshot_date DATE NOT NULL,

    opening_stock INT NOT NULL DEFAULT 0,
    units_received INT NOT NULL DEFAULT 0,
    units_transfused INT NOT NULL DEFAULT 0,

    emergency_requests INT NOT NULL DEFAULT 0,

    units_expired INT NOT NULL DEFAULT 0,

    units_transferred_in INT NOT NULL DEFAULT 0,
    units_transferred_out INT NOT NULL DEFAULT 0,

    closing_stock INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_snapshot_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_snapshot_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    UNIQUE KEY uq_inventory_snapshot
        (
            hospital_id,
            blood_group_id,
            snapshot_date
        ),

    INDEX idx_snapshot_date
        (snapshot_date)
);


-- ============================================================
-- 6. DEMAND HISTORY
-- ============================================================
-- Historical blood demand.
-- This becomes the primary dataset for ML forecasting.

CREATE TABLE IF NOT EXISTS demand_history (
    demand_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    hospital_id INT NOT NULL,
    blood_group_id INT NOT NULL,

    demand_date DATE NOT NULL,

    units_requested INT NOT NULL DEFAULT 0,
    units_fulfilled INT NOT NULL DEFAULT 0,

    emergency_requests INT NOT NULL DEFAULT 0,

    rejected_requests INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_demand_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_demand_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    UNIQUE KEY uq_demand_history
        (
            hospital_id,
            blood_group_id,
            demand_date
        ),

    INDEX idx_demand_date
        (demand_date),

    INDEX idx_demand_hospital_group
        (
            hospital_id,
            blood_group_id
        )
);


-- ============================================================
-- 7. INTER-HOSPITAL TRANSFERS
-- ============================================================
-- Physical movement of blood units between hospitals.

CREATE TABLE IF NOT EXISTS inter_hospital_transfers (
    transfer_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    unit_id VARCHAR(50) NOT NULL,

    source_hospital_id INT NOT NULL,
    destination_hospital_id INT NOT NULL,

    transfer_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    transfer_status VARCHAR(30) NOT NULL DEFAULT 'REQUESTED',

    reason VARCHAR(255),

    initiated_by VARCHAR(100),

    completed_at DATETIME,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transfer_unit
        FOREIGN KEY (unit_id)
        REFERENCES blood_units(unit_id),

    CONSTRAINT fk_transfer_source
        FOREIGN KEY (source_hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_transfer_destination
        FOREIGN KEY (destination_hospital_id)
        REFERENCES hospitals(hospital_id),

    INDEX idx_transfer_source
        (source_hospital_id),

    INDEX idx_transfer_destination
        (destination_hospital_id),

    INDEX idx_transfer_status
        (transfer_status)
);


-- ============================================================
-- 8. FORECASTS
-- ============================================================
-- Stores predictions generated by Python ML models.

CREATE TABLE IF NOT EXISTS forecasts (
    forecast_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    hospital_id INT NOT NULL,
    blood_group_id INT NOT NULL,

    forecast_date DATE NOT NULL,
    target_date DATE NOT NULL,

    predicted_demand DECIMAL(10,2) NOT NULL,

    lower_bound DECIMAL(10,2),
    upper_bound DECIMAL(10,2),

    model_name VARCHAR(100) NOT NULL,
    model_version VARCHAR(50),

    confidence_score DECIMAL(5,4),

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_forecast_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_forecast_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    UNIQUE KEY uq_forecast
        (
            hospital_id,
            blood_group_id,
            forecast_date,
            target_date,
            model_name
        ),

    INDEX idx_forecast_target_date
        (target_date)
);


-- ============================================================
-- 9. INVENTORY RECOMMENDATIONS
-- ============================================================
-- Converts forecasted demand into operational stock targets.

CREATE TABLE IF NOT EXISTS inventory_recommendations (
    recommendation_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    hospital_id INT NOT NULL,
    blood_group_id INT NOT NULL,

    recommendation_date DATE NOT NULL,

    forecasted_demand DECIMAL(10,2) NOT NULL,

    safety_stock DECIMAL(10,2) NOT NULL DEFAULT 0,

    emergency_buffer DECIMAL(10,2) NOT NULL DEFAULT 0,

    recommended_target_stock DECIMAL(10,2) NOT NULL,

    current_stock INT NOT NULL DEFAULT 0,

    stock_gap DECIMAL(10,2) NOT NULL DEFAULT 0,

    recommendation_type VARCHAR(40),

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_recommendation_hospital
        FOREIGN KEY (hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_recommendation_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    INDEX idx_recommendation_date
        (recommendation_date)
);


-- ============================================================
-- 10. REDISTRIBUTION RECOMMENDATIONS
-- ============================================================
-- AI/optimization recommendations for moving blood
-- from surplus hospitals to shortage hospitals.

CREATE TABLE IF NOT EXISTS redistribution_recommendations (
    recommendation_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    source_hospital_id INT NOT NULL,
    destination_hospital_id INT NOT NULL,

    blood_group_id INT NOT NULL,

    recommended_units INT NOT NULL,

    priority_score DECIMAL(10,4),

    reason VARCHAR(500),

    recommended_date DATE NOT NULL,

    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_redistribution_source
        FOREIGN KEY (source_hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_redistribution_destination
        FOREIGN KEY (destination_hospital_id)
        REFERENCES hospitals(hospital_id),

    CONSTRAINT fk_redistribution_blood_group
        FOREIGN KEY (blood_group_id)
        REFERENCES blood_groups(blood_group_id),

    INDEX idx_redistribution_date
        (recommended_date),

    INDEX idx_redistribution_status
        (status)
);