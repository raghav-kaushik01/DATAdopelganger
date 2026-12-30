"""Tests for Module 1 — Customer Segmentation Engine.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from business.segmentation import (
    segment_population,
    segment_summary,
    SEGMENT_FEATURES,
    SEGMENT_COL,
    LABEL_COL,
)


def make_population(n: int = 600) -> pd.DataFrame:
    """Synthetic population with three distinct behavioural groups."""
    rng = np.random.default_rng(5)
    group = rng.choice(["budget", "spender", "churner"], n,
                       p=[0.4, 0.3, 0.3])
    income = np.where(group == "budget", rng.normal(20000, 5000, n),
                      np.where(group == "spender", rng.normal(90000, 20000, n),
                               rng.normal(40000, 10000, n)))
    orders = np.where(group == "spender", rng.poisson(8, n),
                      np.where(group == "budget", rng.poisson(2, n),
                               rng.poisson(4, n)))
    spend = income / 10 + rng.normal(0, 100, n)
    satisfaction = np.where(group == "churner", rng.normal(2, 0.5, n),
                            rng.normal(4, 0.8, n))
    churned = rng.random(n) < np.clip(4 - satisfaction, 0, 1) * 0.5
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "age": rng.integers(18, 80, n),
        "income": income,
        "orders_per_month": orders,
        "spend_per_order": np.maximum(spend, 10),
        "tenure_months": rng.integers(1, 60, n),
        "loyalty_points": orders * 5,
        "satisfaction": satisfaction.round(1),
        "discount_sensitivity": rng.integers(1, 6, n),
        "churned": churned,
    })


def test_segmentation_adds_columns():
    pop = make_population()
    out = segment_population(pop, method="kmeans", n_clusters=3)
    assert SEGMENT_COL in out.columns
    assert LABEL_COL in out.columns
    assert len(out) == len(pop)


def test_segmentation_all_methods():
    pop = make_population()
    for method in ["kmeans", "hierarchical", "dbscan"]:
        out = segment_population(pop, method=method, n_clusters=3)
        assert SEGMENT_COL in out.columns


def test_segment_summary_stats():
    pop = make_population()
    segmented = segment_population(pop, method="kmeans", n_clusters=3)
    stats = segment_summary(segmented)
    assert set(["customers", "income", "churn_rate"]).issubset(stats.columns)
    assert stats["customers"].sum() == len(segmented)


def test_auto_labels_are_meaningful():
    pop = make_population()
    segmented = segment_population(pop, method="kmeans", n_clusters=3)
    labels = set(segmented[LABEL_COL].unique())
    # should produce at least one business-meaningful label
    assert any(lbl in {"Potential Churners", "High-Spenders",
                       "Frequent Buyers", "Budget-Conscious",
                       "Standard Customers"} for lbl in labels)


def test_invalid_method_raises():
    pop = make_population()
    try:
        segment_population(pop, method="invalid")
        assert False, "should have raised"
    except ValueError:
        pass


def test_segmentation_does_not_mutate_input():
    pop = make_population()
    original_cols = list(pop.columns)
    segment_population(pop, method="kmeans", n_clusters=3)
    assert list(pop.columns) == original_cols
