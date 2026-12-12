"""Generate a realistic, fictional telecom subscription customer dataset."""

from pathlib import Path

import numpy as np
import pandas as pd


def generate_data(row_count: int = 3000, random_seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(random_seed)
    first_names = [
        "Aarav", "Maya", "Leo", "Priya", "Noah", "Zara", "Ethan", "Isha",
        "Lucas", "Anika", "Owen", "Nia", "Rohan", "Meera", "Sam", "Leah",
    ]
    last_names = [
        "Patel", "Garcia", "Kim", "Shah", "Brown", "Wilson", "Singh", "Thomas",
    ]

    tenure = rng.integers(1, 73, row_count)
    contract = rng.choice(
        ["Month-to-month", "One year", "Two year"],
        row_count,
        p=[0.52, 0.28, 0.20],
    )
    monthly_charge = np.round(
        rng.normal(78, 22, row_count).clip(35, 145), 2
    )
    payment_method = rng.choice(
        ["Electronic check", "Mailed check", "Credit card", "Bank transfer"],
        row_count,
        p=[0.34, 0.14, 0.31, 0.21],
    )
    support_interactions = rng.poisson(1.2, row_count).clip(0, 8)
    usage_gb = np.round(rng.gamma(2.5, 18, row_count).clip(5, 180), 1)
    overdue_notices = rng.binomial(2, 0.12, row_count)

    churn_score = (
        -0.025 * tenure
        + 0.018 * monthly_charge
        + 0.24 * support_interactions
        + 0.55 * overdue_notices
        + np.where(contract == "Month-to-month", 0.75, 0)
        + np.where(contract == "One year", 0.18, 0)
        + np.where(payment_method == "Electronic check", 0.30, 0)
        + rng.normal(0, 0.55, row_count)
    )
    churn_probability = 1 / (1 + np.exp(-(churn_score - 0.75)))
    churned = rng.binomial(1, churn_probability)

    data = pd.DataFrame(
        {
            "customer_id": [f"CUST-{i:05d}" for i in range(1, row_count + 1)],
            "customer_name": [
                f"{rng.choice(first_names)} {rng.choice(last_names)}"
                for _ in range(row_count)
            ],
            "tenure_months": tenure,
            "contract_type": contract,
            "monthly_charge": monthly_charge,
            "payment_method": payment_method,
            "support_interactions": support_interactions,
            "usage_gb": usage_gb,
            "overdue_notices": overdue_notices,
            "churned": churned,
        }
    )
    data["total_charges"] = np.round(
        data["tenure_months"] * data["monthly_charge"] * rng.uniform(0.88, 1.02, row_count),
        2,
    )
    return data


if __name__ == "__main__":
    output_path = Path(__file__).resolve().parent / "synthetic_customer_churn.csv"
    generate_data().to_csv(output_path, index=False)
    print(f"Generated {output_path}")
