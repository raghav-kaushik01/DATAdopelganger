"""Tests for Module 4 — What-if Scenario Engine.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from business.churn import train_churn_models, predict_churn_risk
from business.scenarios import run_scenario, compare_scenarios


def make_population(n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(23)
    satisfaction = rng.integers(1, 6, n)
    churn_prob = np.clip(0.7 - 0.12 * (satisfaction - 1), 0.02, 0.9)
    churned = rng.random(n) < churn_prob
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "age": rng.integers(18, 80, n),
        "income": rng.lognormal(10, 0.5, n),
        "orders_per_month": rng.poisson(4, n),
        "spend_per_order": rng.lognormal(7, 0.5, n),
        "tenure_months": rng.integers(1, 60, n),
        "loyalty_points": rng.integers(0, 50, n),
        "satisfaction": satisfaction,
        "discount_sensitivity": rng.integers(1, 6, n),
        "churned": churned,
    })


def _with_risk(pop: pd.DataFrame) -> pd.DataFrame:
    trained = train_churn_models(pop)
    return predict_churn_risk(pop, trained)


def test_run_scenario_returns_distributions():
    pop = _with_risk(make_population())
    result = run_scenario(pop, {"price_change_pct": 10}, n_simulations=50)
    for key in ["revenue", "churn_rate", "retention_rate"]:
        assert "mean" in result[key]
        assert "ci95_low" in result[key]
        assert "ci95_high" in result[key]
    rev = result["revenue"]
    assert rev["ci95_low"] <= rev["mean"] <= rev["ci95_high"]


def test_run_scenario_uncertainty_range():
    pop = _with_risk(make_population())
    result = run_scenario(pop, {"price_change_pct": 10}, n_simulations=100)
    rev = result["revenue"]
    assert rev["ci95_low"] < rev["ci95_high"]


def test_compare_scenarios_includes_baseline():
    pop = _with_risk(make_population())
    comparison = compare_scenarios(
        pop,
        [{"price_change_pct": 10}, {"retention_campaign": 0.2}],
        n_simulations=50,
    )
    assert list(comparison["scenario"]) == ["baseline", "scenario_0", "scenario_1"]
    assert "revenue_ci95" in comparison.columns


def test_price_scenario_changes_revenue():
    pop = _with_risk(make_population())
    baseline = run_scenario(pop, {}, n_simulations=100)
    price_up = run_scenario(pop, {"price_change_pct": 10}, n_simulations=100)
    # a price increase should change the expected revenue
    assert abs(baseline["revenue"]["mean"] - price_up["revenue"]["mean"]) > 0
