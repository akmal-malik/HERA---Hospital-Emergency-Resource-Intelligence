-- HERA TEST DATABASE
-- Dedicated integration-test database. Never use for production data.

CREATE DATABASE IF NOT EXISTS hera_test
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
