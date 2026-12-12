"""Calculate revenue at risk and a sample retention campaign impact."""

import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def evaluate_retention(
    retention_coverage: float = 0.20,
    retention_success_rate: float = 0.30,
) -> dict:
    """Estimate how much monthly recurring revenue targeted outreach protects."""
    scored_path = OUTPUT_DIR / "customer_churn_scored.csv"
    scored = pd.read_csv(scored_path)

    total_mrr = scored["mrr"].sum()
    revenue_at_risk = scored["revenue_at_risk"].sum()
    high_risk = scored[scored["risk_tier"] == "High"]

    target_count = max(1, int(len(scored) * retention_coverage))
    priority_customers = scored.sort_values(
        "churn_probability", ascending=False
    ).head(target_count)
    projected_revenue_saved = (
        priority_customers["revenue_at_risk"] * retention_success_rate
    ).sum()

    summary = {
        "total_mrr": round(total_mrr, 2),
        "revenue_at_risk": round(revenue_at_risk, 2),
        "high_risk_customers": int(len(high_risk)),
        "priority_customer_count": int(len(priority_customers)),
        "retention_coverage_pct": round(retention_coverage * 100, 2),
        "assumed_retention_success_pct": round(retention_success_rate * 100, 2),
        "projected_monthly_revenue_saved": round(projected_revenue_saved, 2),
        "projected_annual_revenue_saved": round(projected_revenue_saved * 12, 2),
    }
    (OUTPUT_DIR / "retention_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    priority_output = priority_customers[
        [
            "customer_id", "customer_name", "contract_type", "monthly_charge",
            "churn_probability", "risk_tier", "revenue_at_risk",
            "recommended_action",
        ]
    ]
    priority_output.to_csv(
        OUTPUT_DIR / "priority_retention_targets.csv", index=False
    )
    return summary


def main() -> None:
    if not (OUTPUT_DIR / "customer_churn_scored.csv").exists():
        raise FileNotFoundError(
            "Run src/pipeline.py before evaluating retention."
        )
    summary = evaluate_retention()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
