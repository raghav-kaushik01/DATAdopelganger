"""
Module 3 — Churn & Retention Simulator

Estimates customer churn and experiments with retention strategies.

Techniques:
  - Logistic Regression   : interpretable baseline churn model
  - Random Forest         : captures non-linear churn drivers
  - Gradient Boosting     : strong predictive churn model
  - Survival analysis     : how churn risk evolves with customer tenure
    (a simplified Kaplan-Meier style survival curve)

Outputs:
  - trained churn models with quality metrics
  - per-customer churn risk scores
  - high-risk customer / segment identification
  - retention-strategy simulation (how much churn a strategy removes)
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

CHURN_FEATURES = [
    "age", "income", "orders_per_month", "spend_per_order",
    "tenure_months", "loyalty_points", "satisfaction", "discount_sensitivity",
]
RISK_COL = "churn_risk"


def train_churn_models(
    df: pd.DataFrame, features: Optional[list] = None, test_size: float = 0.2
) -> Dict[str, dict]:
    """Train logistic, Random Forest and Gradient Boosting churn models.

    Returns a dict mapping model name -> {"model": fitted_model,
    "scaler": scaler, "metrics": {...}}.
    """
    features = features or CHURN_FEATURES
    X = df[features].copy()
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce")
    X = X.fillna(X.median())

    y = df["churned"].astype(int).to_numpy()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=y
    )

    scaler = StandardScaler().fit(X_train)
    X_train_s = scaler.transform(X_train)
    X_test_s = scaler.transform(X_test)

    models = {
        "logistic": LogisticRegression(max_iter=1000),
        "random_forest": RandomForestClassifier(
            n_estimators=100, random_state=42
        ),
        "gradient_boosting": GradientBoostingClassifier(random_state=42),
    }

    results: Dict[str, dict] = {}
    for name, model in models.items():
        model.fit(X_train_s, y_train)
        pred = model.predict(X_test_s)
        prob = model.predict_proba(X_test_s)[:, 1]
        accuracy = float((pred == y_test).mean())
        auc = _roc_auc(y_test, prob)
        results[name] = {
            "model": model,
            "scaler": scaler,
            "features": features,
            "metrics": {"accuracy": round(accuracy, 4), "roc_auc": round(auc, 4)},
        }
    return results


def _roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Simple ROC-AUC via rank (Mann-Whitney U) — no extra dependency."""
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob)
    pos = y_prob[y_true == 1]
    neg = y_prob[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    # P(score_pos > score_neg)
    greater = (pos[:, None] > neg[None, :]).sum()
    equal = (pos[:, None] == neg[None, :]).sum()
    return float((greater + 0.5 * equal) / (len(pos) * len(neg)))


def predict_churn_risk(df: pd.DataFrame, trained: Dict[str, dict], model_name: str = "gradient_boosting") -> pd.DataFrame:
    """Add a churn-risk score (probability) column using the chosen model."""
    spec = trained[model_name]
    X = df[spec["features"]].copy()
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce")
    X = X.fillna(X.median())
    prob = spec["model"].predict_proba(spec["scaler"].transform(X))[:, 1]
    out = df.copy()
    out[RISK_COL] = prob
    return out


def identify_high_risk(
    df: pd.DataFrame, risk_col: str = RISK_COL, threshold: float = 0.6
) -> Dict[str, object]:
    """Identify high-risk customers and their segment distribution."""
    high = df[df[risk_col] >= threshold]
    segment_dist = (
        high["segment_label"].value_counts().to_dict() if "segment_label" in high.columns else {}
    )
    return {
        "threshold": threshold,
        "n_high_risk": int(len(high)),
        "high_risk_fraction": round(len(high) / len(df), 4),
        "avg_risk": round(float(df[risk_col].mean()), 4),
        "by_segment": {str(k): int(v) for k, v in segment_dist.items()},
        "high_risk_customers": high.index.tolist(),
    }


def simulate_retention(
    df: pd.DataFrame,
    strategy: str,
    effectiveness: float,
    target_segment: Optional[str] = None,
    risk_col: str = RISK_COL,
) -> Dict[str, float]:
    """Simulate a retention strategy and estimate the churn it removes.

    effectiveness is the fraction of churn probability removed for the
    targeted customers (0.20 = 20% relative reduction).

    Strategies: "discount", "loyalty_benefits", "personalised_offer".
    """
    if strategy not in {"discount", "loyalty_benefits", "personalised_offer"}:
        raise ValueError(f"Unknown retention strategy: '{strategy}'")

    mask = pd.Series(True, index=df.index)
    if target_segment is not None:
        mask = df["segment_label"] == target_segment

    churn_prob = df[risk_col].clip(0, 1)
    # new churn probability for targeted customers
    churn_prob_new = churn_prob.copy()
    churn_prob_new[mask] = churn_prob_new[mask] * (1.0 - effectiveness)

    # expected churned customers after strategy
    expected_churn_base = float(churn_prob.mean())
    expected_churn_new = float(churn_prob_new.mean())
    customers_saved = int(round((expected_churn_base - expected_churn_new) * len(df)))

    return {
        "strategy": strategy,
        "effectiveness": effectiveness,
        "target_segment": target_segment or "all",
        "customers_targeted": int(mask.sum()),
        "expected_churn_rate_baseline": round(expected_churn_base, 4),
        "expected_churn_rate_new": round(expected_churn_new, 4),
        "customers_saved_estimate": customers_saved,
    }


def survival_by_tenure(df: pd.DataFrame, n_buckets: int = 10) -> pd.DataFrame:
    """Survival analysis: how the probability of still being a customer
    changes with tenure (simplified Kaplan-Meier style curve).

    Returns a DataFrame with tenure bucket, customers, churn rate and
    survival probability (fraction still active in that tenure bucket).
    """
    data = df.copy()
    data["tenure_bucket"] = pd.cut(
        data["tenure_months"], bins=n_buckets, labels=False, include_lowest=True
    )
    grouped = data.groupby("tenure_bucket").agg(
        customers=("customer_id", "count"),
        churn_rate=("churned", "mean"),
    )
    # survival probability = fraction of customers in the bucket still
    # active (1 - churn rate): a per-tenure retention curve.
    grouped["survival_probability"] = 1 - grouped["churn_rate"]
    return grouped.round(4)
