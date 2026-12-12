# Power BI Dashboard Build Guide

## Data setup

1. Open Power BI Desktop and select **Get data > Text/CSV**.
2. Import `outputs/customer_churn_scored.csv`, `outputs/segment_summary.csv`, `outputs/churn_drivers.csv`, `outputs/model_metrics.csv`, and `outputs/priority_retention_targets.csv`.
3. Confirm data types:
   - `monthly_charge`, `mrr`, `revenue_at_risk`, and `churn_probability` are decimal numbers.
   - `customer_id`, `risk_tier`, `contract_type`, and `payment_method` are text.
   - `target`, `tenure_months`, `support_interactions`, and `usage_gb` are whole numbers.
4. Use **Customer ID** as a unique key in the scored table. Create a relationship only if a separate customer table is added.
5. Add an imported `Date` table for scheduled refresh demonstrations, or treat the CSV snapshot as a static reporting period.

## Page 1: Executive Churn & Revenue Overview

Place these KPI cards at the top:

- **Total MRR:** `SUM(customer_churn_scored[mrr])`
- **Revenue at Risk:** `SUM(customer_churn_scored[revenue_at_risk])`
- **Churned Customers:** `SUM(customer_churn_scored[target])`
- **Customer Count:** `DISTINCTCOUNT(customer_churn_scored[customer_id])`
- **Churn Rate:** `DIVIDE([Churned Customers], [Customer Count])`
- **High-Risk Customers:** count of customers where `risk_tier = "High"`
- **Projected Revenue Saved:** sum of `revenue_at_risk` for priority targets multiplied by the selected campaign success assumption.

Use these exact DAX measures:

```DAX
Total MRR =
SUM ( customer_churn_scored[mrr] )
```

```DAX
Revenue at Risk =
SUM ( customer_churn_scored[revenue_at_risk] )
```

```DAX
Customer Count =
DISTINCTCOUNT ( customer_churn_scored[customer_id] )
```

```DAX
Churned Customers =
SUM ( customer_churn_scored[target] )
```

```DAX
Churn Rate % =
DIVIDE ( [Churned Customers], [Customer Count], 0 )
```

```DAX
High-Risk Customers =
CALCULATE (
    [Customer Count],
    customer_churn_scored[risk_tier] = "High"
)
```

```DAX
At-Risk MRR by Selected Segment =
CALCULATE (
    [Revenue at Risk],
    customer_churn_scored[risk_tier] IN { "High", "Medium" }
)
```

Add this what-if parameter for a campaign success assumption:

**Modeling > New parameter > Numeric range:** name `Retention Success`, minimum `0`, maximum `0.50`, increment `0.05`, default `0.30`.

```DAX
Projected Revenue Saved =
SUMX (
    FILTER (
        customer_churn_scored,
        customer_churn_scored[risk_tier] = "High"
    ),
    customer_churn_scored[revenue_at_risk] * 'Retention Success'[Retention Success Value]
)
```

Suggested visuals:

- Cards: Total MRR, Revenue at Risk, Churn Rate, High-Risk Customers.
- Clustered column chart: contract type on axis, Revenue at Risk as values.
- Clustered bar chart: risk tier on axis, Customer Count as values.
- Line or column chart: tenure bucket requires a calculated or SQL-provided bucket; use the segment table.
- Donut chart: customer count by contract type.
- Bar chart: churn driver and permutation importance from `churn_drivers`.
- Slicers: contract type, payment method, tenure group, risk tier.

Layout: dark navy title area, four KPI cards, left-side segment column chart, right-side churn-risk distribution, and a bottom driver chart.

## Page 2: High-Risk Customer Retention Action Table

Add a table using `priority_retention_targets.csv` or filter `customer_churn_scored` to `High` risk. Recommended columns:

- Customer ID
- Customer Name
- Contract Type
- Monthly Charge
- Churn Probability
- Risk Tier
- Revenue at Risk
- Recommended Action

Conditional formatting:

- Churn Probability: red for above 0.70, amber from 0.40 to 0.70, green below 0.40.
- Revenue at Risk: data bar.
- Risk Tier: red/amber/green background rules.

Add a slicer for `recommended_action`, and sort the table descending by churn probability.

```DAX
Priority Retention Target =
IF (
    customer_churn_scored[churn_probability] >= 0.70,
    "Immediate outreach",
    IF (
        customer_churn_scored[churn_probability] >= 0.40,
        "Review and monitor",
        "Standard nurturing"
    )
)
```

```DAX
Targeted MRR =
CALCULATE (
    [Total MRR],
    TOPN (
        20,
        ALL ( customer_churn_scored[customer_id] ),
        customer_churn_scored[churn_probability],
        DESC
    )
)
```

The page should include a button or text note linking back to the executive page. Keep no personal fields besides fictional customer names and IDs.

## Interview talking points

- SQL-first feature creation uses CTEs, CASE statements, joins, views, and KPI aggregations.
- The model compares Logistic Regression, Random Forest, and Gradient Boosting using a stratified holdout set.
- ROC-AUC is the primary model-selection metric.
- Permutation importance provides an inspectable, SHAP-style ranking without requiring a third-party SHAP package.
- Revenue at risk is expected monthly loss estimated as churn probability times monthly charge.
- The 20% targeting example and 30% success assumption are explicitly scenario assumptions, not guarantees.
