"""Tests for Module 2 — Dependency Learning.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from population.learner import learn_dataset
from population.dependencies import learn_dependencies


def make_dep_df() -> pd.DataFrame:
    """Small dataset with known dependencies for testing."""
    rng = np.random.default_rng(11)
    n = 400
    # cat_a drives cat_b
    a = rng.choice(["X", "Y", "Z"], n, p=[0.5, 0.3, 0.2])
    b = np.where(
        a == "X", rng.choice(["p", "q"], n, p=[0.8, 0.2]),
        np.where(a == "Y", rng.choice(["p", "q"], n, p=[0.4, 0.6]),
                 rng.choice(["p", "q"], n, p=[0.1, 0.9])),
    )
    # cat_c drives a numeric
    c = rng.choice(["low", "high"], n, p=[0.5, 0.5])
    num = np.where(c == "low", rng.normal(20, 3, n), rng.normal(60, 5, n))
    # two correlated numerics
    x = rng.normal(0, 1, n)
    y = 0.8 * x + rng.normal(0, 0.5, n)

    return pd.DataFrame({
        "id": np.arange(1, n + 1),
        "cat_a": a,
        "cat_b": b,
        "cat_c": c,
        "num": num,
        "x": x,
        "y": y,
    })


def _learn(df):
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    return profile, deps


def test_numeric_correlation_learned():
    profile, deps = _learn(make_dep_df())
    corr = deps["numeric_correlation"]
    assert "x" in corr and "y" in corr
    # x and y are strongly correlated (0.8)
    assert abs(corr["x"]["y"]) > 0.6


def test_cat_cat_dependency_found():
    profile, deps = _learn(make_dep_df())
    cat_cat = deps["cat_cat_dependencies"]
    assert "cat_b" in cat_cat
    partners = cat_cat["cat_b"]["partners"]
    assert partners[0]["partner"] == "cat_a"
    assert partners[0]["cramers_v"] > 0.15


def test_conditional_probabilities_learned():
    profile, deps = _learn(make_dep_df())
    partners = deps["cat_cat_dependencies"]["cat_b"]["partners"]
    cond = partners[0]["conditional_probabilities"]
    # P(cat_b = 'p' | cat_a = 'X') should be ~0.8
    assert cond["X"]["p"] > 0.6


def test_cat_num_dependency_found():
    profile, deps = _learn(make_dep_df())
    cat_num = deps["cat_num_dependencies"]
    assert "num" in cat_num
    dep = cat_num["num"]
    assert dep["partner"] == "cat_c"
    stats_by_cat = dep["conditional_stats"]
    # means should differ strongly between low and high
    assert abs(stats_by_cat["low"]["mean"] - stats_by_cat["high"]["mean"]) > 20


def test_identifier_not_in_dependency_learning():
    profile, deps = _learn(make_dep_df())
    assert "id" not in deps["numeric_columns"]
    assert "id" not in deps["categorical_columns"]


def test_multiple_partners_kept():
    """A column with several dependencies keeps more than one partner (top-k)."""
    rng = np.random.default_rng(23)
    n = 600
    root_a = rng.choice(["X", "Y"], n, p=[0.5, 0.5])
    root_b = rng.choice(["P", "Q"], n, p=[0.5, 0.5])
    # target depends on BOTH roots
    target = np.where(
        (root_a == "X") & (root_b == "P"), "high",
        np.where((root_a == "X") | (root_b == "P"), "mid", "low"),
    )
    df = pd.DataFrame({"id": np.arange(n), "root_a": root_a, "root_b": root_b,
                       "target": target})
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    partners = deps["cat_cat_dependencies"]["target"]["partners"]
    partner_names = {d["partner"] for d in partners}
    assert "root_a" in partner_names
    assert "root_b" in partner_names


def test_mutual_pair_resolves_toward_deeper_column():
    """For a mutual pair, the edge kept points to the column with more partners,
    preserving chains like satisfaction -> churned -> is_active."""
    rng = np.random.default_rng(31)
    n = 600
    sat = rng.choice([1, 2, 3, 4, 5], n, p=[0.2, 0.2, 0.2, 0.2, 0.2])
    # churn depends on satisfaction
    churn = rng.random(n) < (0.85 - 0.17 * (sat - 1))
    # is_active is mostly the inverse of churn (mutual with churn)
    is_active = ~churn
    df = pd.DataFrame({"id": np.arange(n), "satisfaction": sat,
                       "churned": churn, "is_active": is_active})
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    cat_cat = deps["cat_cat_dependencies"]
    # chain direction: churned depends on satisfaction; is_active depends on churned
    assert any(d["partner"] == "satisfaction" for d in cat_cat["churned"]["partners"])
    assert any(d["partner"] == "churned" for d in cat_cat["is_active"]["partners"])
