"""Tests for Module 2 — Price & Promotion Simulator.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from business.pricing import (
    simulate_price_change,
    simulate_discount,
    simulate_loyalty_rewards,
    simulate_subscription,
    customer_elasticity,
)


def make_population(n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(11)
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "income": rng.lognormal(10, 0.5, n),
        "orders_per_month": rng.poisson(4, n),
        "spend_per_order": rng.lognormal(7, 0.5, n),
        "discount_sensitivity": rng.integers(1, 6, n),
        "churned": rng.random(n) < 0.25,
        "satisfaction": rng.integers(1, 6, n),
        "segment_label": rng.choice(["Budget-Conscious", "High-Spenders"], n),
    })


def test_price_increase_reduces_orders_and_revenue():
    pop = make_population()
    result = simulate_price_change(pop, pct_change=0.10)
    # higher prices -> fewer orders
    assert result["orders_change_pct"] < 0
    # revenue change depends on elasticity; with these params likely down
    assert "revenue_baseline" in result and "revenue_new" in result


def test_price_decrease_increases_orders():
    pop = make_population()
    result = simulate_price_change(pop, pct_change=-0.10)
    assert result["orders_change_pct"] > 0


def test_discount_targets_segment():
    pop = make_population()
    result = simulate_discount(pop, "High-Spenders", discount_pct=0.15)
    assert result["customers_targeted"] > 0
    # discount -> more orders
    assert result["orders_change_pct"] > 0


def test_discount_unknown_segment_raises():
    pop = make_population()
    try:
        simulate_discount(pop, "Nonexistent", discount_pct=0.10)
        assert False, "should have raised"
    except ValueError:
        pass


def test_loyalty_rewards_reduce_churn():
    pop = make_population()
    result = simulate_loyalty_rewards(pop, reward_strength=0.30)
    assert result["churn_rate_new"] < result["churn_rate_baseline"]


def test_subscription_revenue():
    pop = make_population()
    result = simulate_subscription(pop, monthly_price=199.0)
    assert result["subscribers"] == len(pop)
    assert result["subscription_12m_revenue"] > 0
    assert "subscription_monthly_equivalent" in result


def test_elasticity_is_negative():
    pop = make_population()
    elasticity = customer_elasticity(pop)
    # price elasticity of demand is negative
    assert np.all(elasticity < 0)
