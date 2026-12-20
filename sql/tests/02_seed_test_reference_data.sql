-- HERA TEST REFERENCE DATA
-- Run ONLY against hera_test.

USE hera_test;

INSERT INTO hospitals (
    hospital_id,
    hospital_code,
    hospital_name,
    hospital_type,
    city,
    state,
    contact_number
)
VALUES (
    1,
    'HERA-TEST-H001',
    'HERA Integration Test Hospital',
    'TEST',
    'Test City',
    'Test State',
    '0000000000'
)
ON DUPLICATE KEY UPDATE
    hospital_code = VALUES(hospital_code),
    hospital_name = VALUES(hospital_name),
    hospital_type = VALUES(hospital_type),
    city = VALUES(city),
    state = VALUES(state),
    contact_number = VALUES(contact_number);

INSERT INTO blood_groups (
    blood_group_id,
    blood_group,
    is_rare
)
VALUES (
    7,
    'O+',
    0
)
ON DUPLICATE KEY UPDATE
    blood_group = VALUES(blood_group),
    is_rare = VALUES(is_rare);
