-- ============================================================
-- HERA INTEGRATION TEST FIXTURES
-- RUN ONLY AGAINST hera_test.
-- Resets only the six dedicated test units and their transactions.
-- ============================================================

USE hera_test;

START TRANSACTION;

-- Remove previous audit records for these test units.
DELETE FROM blood_transactions
WHERE unit_id IN (
    'TEST-TRANSACTION-001',
    'TEST-EXPIRED-001',
    'HERA-TEST-EXPIRED-001',
    'HERA-TEST-RESERVE-001',
    'HERA-TEST-TRANSFUSE-001',
    'HERA-TEST-CONCURRENCY-001'
);

-- Recreate/reset all six test units.
INSERT INTO blood_units (
    unit_id,
    hospital_id,
    blood_group_id,
    blood_group,
    collection_date,
    expiry_date,
    fridge_id,
    shelf_id,
    slot_number,
    status,
    donor_id
)
VALUES
(
    'TEST-TRANSACTION-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 30 DAY),
    DATE_ADD(CURDATE(), INTERVAL 180 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 1,
    'TRANSFUSED', 'TEST-DONOR-001'
),
(
    'TEST-EXPIRED-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 100 DAY),
    DATE_SUB(CURDATE(), INTERVAL 1 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 2,
    'AVAILABLE', 'TEST-DONOR-002'
),
(
    'HERA-TEST-EXPIRED-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 100 DAY),
    DATE_SUB(CURDATE(), INTERVAL 1 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 3,
    'AVAILABLE', 'TEST-DONOR-003'
),
(
    'HERA-TEST-RESERVE-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 30 DAY),
    DATE_ADD(CURDATE(), INTERVAL 180 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 4,
    'AVAILABLE', 'TEST-DONOR-004'
),
(
    'HERA-TEST-TRANSFUSE-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 30 DAY),
    DATE_ADD(CURDATE(), INTERVAL 180 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 5,
    'RESERVED', 'TEST-DONOR-005'
),
(
    'HERA-TEST-CONCURRENCY-001',
    1, 7, 'O+',
    DATE_SUB(CURDATE(), INTERVAL 30 DAY),
    DATE_ADD(CURDATE(), INTERVAL 180 DAY),
    'TEST-FRIDGE', 'TEST-SHELF', 6,
    'AVAILABLE', 'TEST-DONOR-006'
)
ON DUPLICATE KEY UPDATE
    hospital_id = VALUES(hospital_id),
    blood_group_id = VALUES(blood_group_id),
    blood_group = VALUES(blood_group),
    collection_date = VALUES(collection_date),
    expiry_date = VALUES(expiry_date),
    fridge_id = VALUES(fridge_id),
    shelf_id = VALUES(shelf_id),
    slot_number = VALUES(slot_number),
    status = VALUES(status),
    donor_id = VALUES(donor_id);

COMMIT;

-- Verify the six fixture records.
SELECT unit_id, hospital_id, blood_group, expiry_date, status
FROM blood_units
WHERE unit_id IN (
    'TEST-TRANSACTION-001',
    'TEST-EXPIRED-001',
    'HERA-TEST-EXPIRED-001',
    'HERA-TEST-RESERVE-001',
    'HERA-TEST-TRANSFUSE-001',
    'HERA-TEST-CONCURRENCY-001'
)
ORDER BY unit_id;
