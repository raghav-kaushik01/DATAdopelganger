"""Tests for Module 5 — Business Intelligence Dashboard.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import json

import pandas as pd

from business.dashboard import generate_dashboard, render_dashboard, save_dashboard


def make_fixtures():
    seg_summary = pd.DataFrame({
        "customers": [100, 200],
        "income": [25000.0, 80000.0],
        "orders_per_month": [2.0, 7.0],
        "spend_per_order": [500.0, 1500.0],
        "satisfaction": [2.0, 4.5],
        "churn_rate": [0.5, 0.1],
    })
    pricing = {
        "revenue_baseline": 100000.0,
        "price_change_pct": 10,
        "revenue_change_pct": -3.2,
        "discount_change_pct": 2.1,
        "subscription": {"subscription_12m_revenue": 500000.0},
    }
    churn = {
        "model_metrics": {"gradient_boosting": {"accuracy": 0.85, "roc_auc": 0.88}},
        "n_high_risk": 120,
        "high_risk_fraction": 0.24,
        "avg_risk": 0.3,
        "by_segment": {"Potential Churners": 80},
    }
    scenarios = pd.DataFrame([
        {"scenario": "baseline", "revenue_mean": 100000.0,
         "revenue_ci95": "95000 - 105000", "churn_rate_mean": 0.3,
         "churn_ci95": "0.28 - 0.32", "retention_rate_mean": 0.7},
        {"scenario": "scenario_0", "revenue_mean": 96000.0,
         "revenue_ci95": "91000 - 101000", "churn_rate_mean": 0.3,
         "churn_ci95": "0.28 - 0.32", "retention_rate_mean": 0.7},
    ])
    retention = {
        "strategy": "discount", "effectiveness": 0.2,
        "target_segment": "Potential Churners", "customers_targeted": 120,
        "expected_churn_rate_baseline": 0.5, "expected_churn_rate_new": 0.4,
        "customers_saved_estimate": 12,
    }
    return seg_summary, pricing, churn, scenarios, retention


def test_dashboard_has_all_sections():
    seg, pricing, churn, scenarios, retention = make_fixtures()
    report = generate_dashboard(seg, pricing, churn, scenarios, retention)
    for section in ["overview", "segments", "revenue", "churn", "retention", "scenarios"]:
        assert section in report


def test_dashboard_overview_values():
    seg, pricing, churn, scenarios, retention = make_fixtures()
    report = generate_dashboard(seg, pricing, churn, scenarios, retention)
    assert report["overview"]["estimated_revenue"] == 100000.0
    assert report["overview"]["predicted_churn_rate"] == 0.3
    assert report["overview"]["n_segments"] == 2


def test_render_dashboard_text():
    seg, pricing, churn, scenarios, retention = make_fixtures()
    report = generate_dashboard(seg, pricing, churn, scenarios, retention)
    text = render_dashboard(report)
    assert "BUSINESS INTELLIGENCE DASHBOARD" in text
    assert "CUSTOMER SEGMENTS" in text
    assert "SCENARIO COMPARISON" in text


def test_save_dashboard_json(tmp_path):
    seg, pricing, churn, scenarios, retention = make_fixtures()
    report = generate_dashboard(seg, pricing, churn, scenarios, retention)
    path = save_dashboard(report, str(tmp_path / "dashboard.json"))
    with open(path) as f:
        loaded = json.load(f)
    assert loaded["overview"]["estimated_revenue"] == 100000.0
