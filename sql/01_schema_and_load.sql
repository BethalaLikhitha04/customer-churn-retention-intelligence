-- SQLite schema for the Customer Churn & Revenue Retention project.
-- The Python pipeline loads the CSV into these tables with pandas.to_sql().

DROP TABLE IF EXISTS usage_records;
DROP TABLE IF EXISTS billing_records;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    tenure_months INTEGER NOT NULL,
    contract_type TEXT NOT NULL,
    monthly_charge REAL NOT NULL,
    payment_method TEXT NOT NULL,
    churned INTEGER NOT NULL CHECK (churned IN (0, 1))
);

CREATE TABLE billing_records (
    customer_id TEXT NOT NULL,
    monthly_charge REAL NOT NULL,
    total_charges REAL NOT NULL,
    overdue_notices INTEGER NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE usage_records (
    customer_id TEXT NOT NULL,
    usage_gb REAL NOT NULL,
    support_interactions INTEGER NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE INDEX idx_customers_contract ON customers(contract_type);
CREATE INDEX idx_customers_churn ON customers(churned);
CREATE INDEX idx_billing_customer ON billing_records(customer_id);
CREATE INDEX idx_usage_customer ON usage_records(customer_id);
