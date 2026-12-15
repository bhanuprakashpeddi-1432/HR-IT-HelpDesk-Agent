-- Synthetic data. Use in a local demo database only.
BEGIN;
CREATE TABLE IF NOT EXISTS employee_leave (
    employee_id VARCHAR(8) PRIMARY KEY,
    annual_entitlement SMALLINT NOT NULL CHECK (annual_entitlement >= 0),
    days_used SMALLINT NOT NULL CHECK (days_used BETWEEN 0 AND annual_entitlement)
);
INSERT INTO employee_leave VALUES ('E102',18,6),('E205',18,9)
ON CONFLICT (employee_id) DO NOTHING;
COMMIT;
