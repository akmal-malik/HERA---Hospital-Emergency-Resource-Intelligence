-- ============================================================
-- HERA ◆ REFERENCE DATA
-- MySQL 5.7 Compatible
-- ============================================================

USE hera;


-- ============================================================
-- 1. HOSPITALS
-- ============================================================
-- Synthetic hospitals for HERA development/testing.
-- These are NOT real hospital records.

INSERT INTO hospitals (
    hospital_code,
    hospital_name,
    hospital_type,
    city,
    state,
    contact_number
)
VALUES
(
    'HERA-H001',
    'HERA Central Medical Center',
    'TERTIARY',
    'Ludhiana',
    'Punjab',
    '+91-0000000001'
),
(
    'HERA-H002',
    'HERA General Hospital',
    'GENERAL',
    'Ludhiana',
    'Punjab',
    '+91-0000000002'
),
(
    'HERA-H003',
    'HERA Trauma & Emergency Institute',
    'TRAUMA',
    'Chandigarh',
    'Chandigarh',
    '+91-0000000003'
),
(
    'HERA-H004',
    'HERA Women and Maternity Hospital',
    'MATERNITY',
    'Jalandhar',
    'Punjab',
    '+91-0000000004'
),
(
    'HERA-H005',
    'HERA Community Hospital',
    'COMMUNITY',
    'Amritsar',
    'Punjab',
    '+91-0000000005'
);


-- ============================================================
-- 2. BLOOD GROUPS
-- ============================================================

INSERT INTO blood_groups (
    blood_group,
    is_rare
)
VALUES
('A+', 0),
('A-', 0),
('B+', 0),
('B-', 0),
('AB+', 0),
('AB-', 0),
('O+', 0),
('O-', 0);


-- ============================================================
-- 3. VERIFY INSERTED DATA
-- ============================================================

SELECT
    hospital_id,
    hospital_code,
    hospital_name,
    hospital_type,
    city,
    state
FROM hospitals
ORDER BY hospital_id;


SELECT
    blood_group_id,
    blood_group,
    is_rare
FROM blood_groups
ORDER BY blood_group_id;