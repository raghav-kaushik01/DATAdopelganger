"""
Module 4 — What-if Scenario Engine

Lets users change assumptions and compare scenarios, e.g.:
  - What if income increases?
  - What if prices increase?
  - What if a new subscription tier launches?
  - What if marketing expenditure doubles?

Technique: scenario modelling + Monte Carlo simulation. Each scenario is
run many times with random noise drawn around the model parameters, producing
a distribution of outcomes (not a single number). This yields uncertainty
ranges (e.g. 95% confidence intervals) for revenue, churn and retention.

A scenario is a dict of parameter changes, e.g.:
    {
        "price_change_pct": 10,      # +10% prices
        "income_change_pct": 5,      # +5% customer income
        "marketing_multiplier": 2.0, # double marketing spend
        "retention_campaign": 0.20,  # 20% churn reduction
    }
All keys are optional.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .churn import RISK_COL
from .pricing import BASE_ELASTICITY, _normalise, _revenue


def _apply_scenario(
    df: pd.DataFrame, scenario: dict, rng: np.random.Generator
) -> Dict[str, float]:
    """Apply one scenario (one Monte Carlo draw) and compute outcomes.

    Outcomes: revenue, churn_rate, retention_rate.
    Noise is drawn around elasticity and retention effectiveness so each
    simulation differs — that is the Monte Carlo part.
    """
    work = df.copy()

    # --- income change: scales spend and shifts elasticity ---
    # (percentage parameters are given as numbers like 10 for +10%)
    income_change = scenario.get("income_change_pct", 0.0) / 100.0
    if income_change:
        work["income"] = work["income"] * (1 + income_change)

    # --- price change: demand response via elasticity ---
    price_change = scenario.get("price_change_pct", 0.0) / 100.0
    elasticity = BASE_ELASTICITY * (
        1.0
        + 0.5 * _normalise(work["discount_sensitivity"])
        - 0.3 * _normalise(work["income"])
    )
    # Monte Carlo noise on elasticity (±10%)
    elasticity = elasticity * (1 + rng.normal(0, 0.10, len(work)))

    orders = work["orders_per_month"] * (1.0 + elasticity * price_change)
    orders = orders.clip(lower=0)
    spend = work["spend_per_order"] * (1.0 + price_change)

    # --- marketing multiplier: uplift on order volume ---
    marketing = scenario.get("marketing_multiplier", 1.0)
    if marketing != 1.0:
        # each doubling of marketing adds ~15% orders (diminishing returns)
        uplift = 0.15 * np.log2(max(marketing, 0.1))
        orders = orders * (1 + uplift)

    # --- demand randomness: each simulation re-draws per-customer order
    # volume around its mean (lognormal noise, ~30% spread). This is the
    # core of the Monte Carlo: identical assumptions still give a range of
    # outcomes.
    demand_noise = 1.0 + rng.lognormal(0.0, 0.30, len(work))
    orders = orders * demand_noise

    revenue = float((orders * spend).sum())

    # --- retention campaign: reduces churn probability ---
    retention = scenario.get("retention_campaign", 0.0)
    if retention:
        churn_prob = work[RISK_COL].clip(0, 1) * (1 - retention)
        # noise on effectiveness
        churn_prob = churn_prob * (1 + rng.normal(0, 0.05, len(work)))
        churn_prob = churn_prob.clip(0, 1)
        churn_rate = float(churn_prob.mean())
    else:
        churn_rate = float(work[RISK_COL].mean())

    return {
        "revenue": revenue,
        "churn_rate": churn_rate,
        "retention_rate": 1.0 - churn_rate,
    }


def run_scenario(
    df: pd.DataFrame,
    scenario: dict,
    n_simulations: int = 200,
    seed: int = 42,
) -> Dict[str, dict]:
    """Run a scenario with Monte Carlo simulation.

    Returns a dict with, for each outcome, the mean, std and 95% confidence
    interval (uncertainty range), plus the raw simulation samples.
    """
    rng = np.random.default_rng(seed)
    samples = [_apply_scenario(df, scenario, rng) for _ in range(n_simulations)]

    revenues = np.array([s["revenue"] for s in samples])
    churns = np.array([s["churn_rate"] for s in samples])
    retentions = np.array([s["retention_rate"] for s in samples])

    def _summarise(values: np.ndarray) -> dict:
        return {
            "mean": round(float(values.mean()), 2),
            "std": round(float(values.std()), 2),
            "ci95_low": round(float(np.percentile(values, 2.5)), 2),
            "ci95_high": round(float(np.percentile(values, 97.5)), 2),
        }

    return {
        "scenario": scenario,
        "n_simulations": n_simulations,
        "revenue": _summarise(revenues),
        "churn_rate": _summarise(churns),
        "retention_rate": _summarise(retentions),
        "samples": samples,
    }


def compare_scenarios(
    df: pd.DataFrame,
    scenarios: List[dict],
    n_simulations: int = 200,
    seed: int = 42,
) -> pd.DataFrame:
    """Run several scenarios and return a comparison table (mean outcomes
    with uncertainty ranges), including a baseline (empty scenario)."""
    rows = []
    all_scenarios = [{"name": "baseline", "params": {}}] + [
        {"name": f"scenario_{i}", "params": s} for i, s in enumerate(scenarios)
    ]
    for item in all_scenarios:
        result = run_scenario(df, item["params"], n_simulations, seed)
        rows.append({
            "scenario": item["name"],
            "params": item["params"],
            "revenue_mean": result["revenue"]["mean"],
            "revenue_ci95": f"{result['revenue']['ci95_low']} - {result['revenue']['ci95_high']}",
            "churn_rate_mean": result["churn_rate"]["mean"],
            "churn_ci95": f"{result['churn_rate']['ci95_low']} - {result['churn_rate']['ci95_high']}",
            "retention_rate_mean": result["retention_rate"]["mean"],
        })
    return pd.DataFrame(rows)
