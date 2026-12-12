# Customer Churn & Revenue Retention Intelligence System

An end-to-end portfolio project that combines Python, SQLite SQL, scikit-learn, and Power BI preparation files to identify customers likely to churn and prioritize recurring-revenue protection.

## Business problem

Subscription and telecom businesses lose both monthly revenue and future lifetime value when customers cancel. This project estimates individual churn risk using tenure, contract type, monthly charges, payment behavior, usage, overdue notices, and support interactions. It also converts model output into revenue-at-risk and retention actions.

**Monthly Recurring Revenue (MRR)** is the sum of monthly customer charges. **Revenue at risk** is estimated as each customer's monthly charge multiplied by its predicted churn probability.

## Architecture

```text
Synthetic/external CSV
        |
        v
SQLite tables + SQL CTE views
        |
        v
Train/test model comparison
        |
        v
Scored customer export + driver ranking
        |
        v
Retention scenario + Power BI CSV files
```

## Project structure

```text
customer-churn-retention-intelligence/
├── data/
│   └── generate_sample_data.py
├── sql/
│   ├── 01_schema_and_load.sql
│   └── 02_churn_kpis_and_features.sql
├── src/
│   ├── pipeline.py
│   └── evaluate_retention.py
├── powerbi/
│   └── DASHBOARD_GUIDE.md
├── outputs/
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup

```bash
cd customer-churn-retention-intelligence
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python data/generate_sample_data.py
python src/pipeline.py
python src/evaluate_retention.py
```

Windows activation: `.venv\Scripts\activate`.

Place an external CSV in `data/` to use it instead of the generated file. It must contain:

- `customer_id`
- `customer_name`
- `tenure_months`
- `contract_type`
- `monthly_charge`
- `payment_method`
- `support_interactions`
- `usage_gb`
- `overdue_notices`
- `churned`

`total_charges` is optional; if absent, the pipeline derives a fallback from tenure and monthly charge.

## What the pipeline does

1. Creates SQLite customer, billing, and usage tables.
2. Executes CTE-based tenure, contract, and customer-feature views.
3. Trains Logistic Regression, Random Forest, and Gradient Boosting classifiers.
4. Selects the strongest model by ROC-AUC, with F1 as the tie-breaker.
5. Scores every customer and assigns High (>=0.70), Medium (>=0.40), or Low risk.
6. Creates action recommendations for each customer.
7. Exports BI-ready CSV files and model metrics.

## Key outputs

- `outputs/customer_churn_scored.csv`: customer-level model results.
- `outputs/segment_summary.csv`: contract, tenure, and payment-method aggregation.
- `outputs/model_metrics.csv`: accuracy, precision, recall, F1, and ROC-AUC.
- `outputs/churn_drivers.csv`: permutation-importance ranking.
- `outputs/priority_retention_targets.csv`: top 20% of customers by churn probability.
- `outputs/retention_summary.json`: campaign revenue-saved scenario.
- `outputs/customer_churn.db`: local SQLite database.

## Retention scenario

The default campaign targets the top 20% of customers by churn probability and assumes a 30% retention success rate. The pipeline estimates monthly and annual revenue saved:

```text
Projected revenue saved =
sum(priority customer monthly charge * churn probability)
* 30% campaign success assumption
```

These values demonstrate prioritization; they are scenario estimates, not guarantees.

## Modeling notes

- Numeric features are standardized and categorical features are one-hot encoded.
- All train/test splits are stratified.
- Logistic Regression is the interpretable baseline.
- Random Forest and Gradient Boosting provide non-linear comparisons.
- Permutation importance is used as a transparent SHAP-style driver ranking for this dependency-light project.

## Power BI

Follow `powerbi/DASHBOARD_GUIDE.md` to build:

1. **Executive Churn & Revenue Overview:** MRR, revenue at risk, churn rate, high-risk customers, segment charts, and driver ranking.
2. **High-Risk Customer Retention Action Table:** sortable priority customers, revenue at risk, risk tier, and recommended actions.

The guide includes exact DAX formulas and recommended page layout.
