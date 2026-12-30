"""Tests for Module 3 — Churn & Retention Simulator.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from business.churn import (
    train_churn_models,
    predict_churn_risk,
    identify_high_risk,
    simulate_retention,
    survival_by_tenure,
    RISK_COL,
)


def make_population(n: int = 600) -> pd.DataFrame:
    rng = np.random.default_rng(17)
    satisfaction = rng.integers(1, 6, n)
    tenure = rng.integers(1, 60, n)
    # churn strongly depends on low satisfaction and short tenure
    churn_prob = np.clip(0.8 - 0.15 * (satisfaction - 1) - 0.01 * tenure, 0.02, 0.9)
    churned = rng.random(n) < churn_prob
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "age": rng.integers(18, 80, n),
        "income": rng.lognormal(10, 0.5, n),
        "orders_per_month": rng.poisson(4, n),
        "spend_per_order": rng.lognormal(7, 0.5, n),
        "tenure_months": tenure,
        "loyalty_points": rng.integers(0, 50, n),
        "satisfaction": satisfaction,
        "discount_sensitivity": rng.integers(1, 6, n),
        "churned": churned,
        "segment_label": rng.choice(["A", "B"], n),
    })


def test_churn_models_train_and_score():
    pop = make_population()
    trained = train_churn_models(pop)
    assert set(trained.keys()) == {"logistic", "random_forest", "gradient_boosting"}
    for spec in trained.values():
        assert 0.0 <= spec["metrics"]["accuracy"] <= 1.0
        assert 0.0 <= spec["metrics"]["roc_auc"] <= 1.0


def test_predict_churn_risk():
    pop = make_population()
    trained = train_churn_models(pop)
    at_risk = predict_churn_risk(pop, trained, model_name="gradient_boosting")
    assert RISK_COL in at_risk.columns
    assert (at_risk[RISK_COL] >= 0).all()
    assert (at_risk[RISK_COL] <= 1).all()


def test_identify_high_risk():
    pop = make_population()
    trained = train_churn_models(pop)
    at_risk = predict_churn_risk(pop, trained)
    high = identify_high_risk(at_risk, threshold=0.6)
    assert high["n_high_risk"] >= 0
    assert "by_segment" in high


def test_retention_reduces_churn():
    pop = make_population()
    trained = train_churn_models(pop)
    at_risk = predict_churn_risk(pop, trained)
    result = simulate_retention(at_risk, "discount", effectiveness=0.30)
    assert result["expected_churn_rate_new"] < result["expected_churn_rate_baseline"]
    assert result["customers_saved_estimate"] >= 0


def test_retention_invalid_strategy_raises():
    pop = make_population()
    trained = train_churn_models(pop)
    at_risk = predict_churn_risk(pop, trained)
    try:
        simulate_retention(at_risk, "invalid_strategy", effectiveness=0.2)
        assert False, "should have raised"
    except ValueError:
        pass


def test_survival_by_tenure():
    pop = make_population()
    survival = survival_by_tenure(pop, n_buckets=5)
    assert "survival_probability" in survival.columns
    # survival probability is a fraction between 0 and 1
    assert ((survival["survival_probability"] >= 0) &
            (survival["survival_probability"] <= 1)).all()
    assert survival["customers"].sum() == len(pop)
