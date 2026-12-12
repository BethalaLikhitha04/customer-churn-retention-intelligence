"""End-to-end SQLite, SQL feature, machine-learning, and export pipeline."""

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline as SklearnPipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def find_or_generate_data() -> pd.DataFrame:
    """Use an external CSV if supplied, otherwise generate the sample dataset."""
    csv_files = [
        path for path in DATA_DIR.glob("*.csv")
        if path.name != "synthetic_customer_churn.csv"
    ]
    if csv_files:
        data_path = sorted(csv_files)[0]
    else:
        generated = DATA_DIR / "synthetic_customer_churn.csv"
        if not generated.exists():
            import sys
            sys.path.insert(0, str(DATA_DIR))
            from generate_sample_data import generate_data
            generate_data().to_csv(generated, index=False)
        data_path = generated

    data = pd.read_csv(data_path)
    required = [
        "customer_id", "customer_name", "tenure_months", "contract_type",
        "monthly_charge", "payment_method", "support_interactions",
        "usage_gb", "overdue_notices", "churned",
    ]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(
            f"CSV {data_path.name} is missing required columns: {', '.join(missing)}"
        )
    data["total_charges"] = data.get(
        "total_charges",
        data["tenure_months"] * data["monthly_charge"],
    )
    return data


def load_sqlite(database_path: Path, data: pd.DataFrame) -> sqlite3.Connection:
    """Create SQLite tables and load normalized customer, billing, and usage records."""
    connection = sqlite3.connect(database_path)
    schema_sql = (SQL_DIR / "01_schema_and_load.sql").read_text()
    connection.executescript(schema_sql)

    customers = data[
        ["customer_id", "customer_name", "tenure_months", "contract_type",
         "monthly_charge", "payment_method", "churned"]
    ].copy()
    billing = data[
        ["customer_id", "monthly_charge", "total_charges", "overdue_notices"]
    ].copy()
    usage = data[
        ["customer_id", "usage_gb", "support_interactions"]
    ].copy()

    customers.to_sql("customers", connection, if_exists="append", index=False)
    billing.to_sql("billing_records", connection, if_exists="append", index=False)
    usage.to_sql("usage_records", connection, if_exists="append", index=False)

    features_sql = (SQL_DIR / "02_churn_kpis_and_features.sql").read_text()
    connection.executescript(features_sql)
    return connection


def build_segment_summary(features: pd.DataFrame) -> pd.DataFrame:
    """Prepare an export that supports contract, tenure, and payment BI comparisons."""
    features = features.copy()
    features["tenure_group"] = pd.cut(
        features["tenure_months"],
        bins=[-1, 11, 23, 47, float("inf")],
        labels=["0-11 months", "12-23 months", "24-47 months", "48+ months"],
    )
    return (
        features.groupby(
            ["contract_type", "tenure_group", "payment_method"],
            observed=True,
        )
        .agg(
            customer_count=("customer_id", "count"),
            churned_customers=("target", "sum"),
            mrr=("monthly_charge", "sum"),
            average_monthly_charge=("monthly_charge", "mean"),
        )
        .reset_index()
        .assign(
            churn_rate_pct=lambda frame: (
                100 * frame["churned_customers"] / frame["customer_count"]
            ).round(2),
            revenue_at_risk=lambda frame: (
                frame["mrr"] * frame["churned_customers"] / frame["customer_count"]
            ).round(2),
        )
    )


def get_risk_tier(probability: float) -> str:
    if probability >= 0.70:
        return "High"
    if probability >= 0.40:
        return "Medium"
    return "Low"


def get_recommended_action(risk_tier: str, contract_type: str) -> str:
    if risk_tier == "High":
        return "Personal offer + priority support"
    if risk_tier == "Medium":
        return "Retention check-in and plan review"
    if contract_type == "Month-to-month":
        return "Promote contract upgrade"
    return "Monitor and nurture"


def train_and_score(features: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Train three candidates, select by ROC-AUC, and score every customer."""
    target = features["target"]
    model_columns = [
        "tenure_months", "contract_type", "monthly_charge", "payment_method",
        "total_charges", "overdue_notices", "usage_gb", "support_interactions",
    ]
    X = features[model_columns]

    numeric_columns = [
        "tenure_months", "monthly_charge", "total_charges",
        "overdue_notices", "usage_gb", "support_interactions",
    ]
    categorical_columns = ["contract_type", "payment_method"]
    preprocessing = ColumnTransformer(
        [
            ("numeric", StandardScaler(), numeric_columns),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical_columns),
        ]
    )

    models = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=42
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, max_depth=10, class_weight="balanced",
            random_state=42, n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=200, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }

    X_train, X_test, y_train, y_test = train_test_split(
        X, target, test_size=0.25, random_state=42, stratify=target
    )
    metrics = []
    fitted_models = {}

    for name, classifier in models.items():
        model = SklearnPipeline(
            [("preprocessing", preprocessing), ("classifier", classifier)]
        )
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)[:, 1]
        metric = {
            "model": name,
            "accuracy": round(accuracy_score(y_test, predictions), 4),
            "precision": round(precision_score(y_test, predictions, zero_division=0), 4),
            "recall": round(recall_score(y_test, predictions, zero_division=0), 4),
            "f1": round(f1_score(y_test, predictions, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(y_test, probabilities), 4),
        }
        metrics.append(metric)
        fitted_models[name] = model

    metrics_frame = pd.DataFrame(metrics)
    best_name = metrics_frame.sort_values(
        ["roc_auc", "f1"], ascending=False
    ).iloc[0]["model"]
    best_model = fitted_models[best_name]

    probabilities = best_model.predict_proba(X)[:, 1]
    scored = features.copy()
    scored["churn_probability"] = probabilities
    scored["risk_tier"] = [
        get_risk_tier(probability) for probability in probabilities
    ]
    scored["recommended_action"] = [
        get_recommended_action(risk, contract)
        for risk, contract in zip(scored["risk_tier"], scored["contract_type"])
    ]
    scored["revenue_at_risk"] = (
        scored["churn_probability"] * scored["monthly_charge"]
    ).round(2)
    scored["mrr"] = scored["monthly_charge"].round(2)

    result = permutation_importance(
        best_model, X_test, y_test, n_repeats=8, random_state=42, n_jobs=-1
    )
    driver_frame = pd.DataFrame(
        {"driver": model_columns, "importance": result.importances_mean}
    ).sort_values("importance", ascending=False)
    driver_frame["importance"] = driver_frame["importance"].round(6)
    metadata = {
        "best_model": best_name,
        "selection_metric": "ROC-AUC",
        "explainability_method": "Permutation importance (SHAP-style proxy)",
        "test_rows": int(len(y_test)),
        "training_rows": int(len(y_train)),
    }
    return scored, metrics_frame, metadata | {"drivers": driver_frame}


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = find_or_generate_data()
    database_path = OUTPUT_DIR / "customer_churn.db"
    connection = load_sqlite(database_path, data)

    features = pd.read_sql_query(
        "SELECT * FROM customer_features", connection
    )
    segment_summary = build_segment_summary(features)
    scored, metrics, best_metadata = train_and_score(features)
    drivers = best_metadata.pop("drivers")

    scored_output = scored[
        [
            "customer_id", "customer_name", "tenure_months", "contract_type",
            "monthly_charge", "payment_method", "support_interactions",
            "usage_gb", "overdue_notices", "target", "churn_probability",
            "risk_tier", "recommended_action", "revenue_at_risk", "mrr",
        ]
    ].sort_values("churn_probability", ascending=False)
    scored_output.to_csv(OUTPUT_DIR / "customer_churn_scored.csv", index=False)
    segment_summary.to_csv(OUTPUT_DIR / "segment_summary.csv", index=False)
    metrics.to_csv(OUTPUT_DIR / "model_metrics.csv", index=False)
    drivers.to_csv(OUTPUT_DIR / "churn_drivers.csv", index=False)
    (OUTPUT_DIR / "model_summary.json").write_text(
        json.dumps(best_metadata, indent=2), encoding="utf-8"
    )

    print(f"Loaded {len(features):,} customers into {database_path}")
    print(f"Best model: {best_metadata['best_model']}")
    print(metrics.to_string(index=False))
    print(f"Exports written to {OUTPUT_DIR}")
    connection.close()


if __name__ == "__main__":
    main()
