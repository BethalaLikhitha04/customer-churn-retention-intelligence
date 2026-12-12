-- CTE-based KPIs and a customer-level feature table.

DROP VIEW IF EXISTS churn_by_tenure;
CREATE VIEW churn_by_tenure AS
WITH tenure_segments AS (
    SELECT
        customer_id,
        churned,
        CASE
            WHEN tenure_months < 12 THEN '0-11 months'
            WHEN tenure_months < 24 THEN '12-23 months'
            WHEN tenure_months < 48 THEN '24-47 months'
            ELSE '48+ months'
        END AS tenure_group
    FROM customers
)
SELECT
    tenure_group,
    COUNT(*) AS customer_count,
    SUM(churned) AS churned_customers,
    ROUND(100.0 * AVG(churned), 2) AS churn_rate_pct
FROM tenure_segments
GROUP BY tenure_group;

DROP VIEW IF EXISTS churn_by_contract;
CREATE VIEW churn_by_contract AS
SELECT
    contract_type,
    COUNT(*) AS customer_count,
    SUM(churned) AS churned_customers,
    ROUND(100.0 * AVG(churned), 2) AS churn_rate_pct,
    ROUND(SUM(monthly_charge), 2) AS mrr,
    ROUND(SUM(CASE WHEN churned = 1 THEN monthly_charge ELSE 0 END), 2)
        AS revenue_at_risk
FROM customers
GROUP BY contract_type;

DROP VIEW IF EXISTS customer_features;
CREATE VIEW customer_features AS
WITH billing_features AS (
    SELECT
        customer_id,
        monthly_charge,
        total_charges,
        overdue_notices
    FROM billing_records
),
usage_features AS (
    SELECT
        customer_id,
        usage_gb,
        support_interactions
    FROM usage_records
)
SELECT
    c.customer_id,
    c.customer_name,
    c.tenure_months,
    c.contract_type,
    c.monthly_charge,
    c.payment_method,
    b.total_charges,
    b.overdue_notices,
    u.usage_gb,
    u.support_interactions,
    c.churned AS target
FROM customers c
JOIN billing_features b ON c.customer_id = b.customer_id
JOIN usage_features u ON c.customer_id = u.customer_id;
