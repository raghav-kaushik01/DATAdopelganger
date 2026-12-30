"""Tests for Module 1 — Statistical Learning Engine.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from population.learner import learn_dataset, learn_column


def make_df() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    n = 500
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "age": rng.normal(35, 12, n),
        "income": rng.lognormal(10.8, 0.6, n),
        "city": rng.choice(["Delhi", "Mumbai", "Bangalore"], n,
                           p=[0.5, 0.3, 0.2]),
        "score": rng.choice([1, 2, 3, 4, 5], n),
        "is_active": rng.random(n) < 0.8,
        "signup_date": pd.Timestamp("2023-01-01") + pd.to_timedelta(
            rng.integers(0, 365, n), unit="D"),
    })


def test_identifier_column_is_not_fitted():
    df = make_df()
    profile = learn_dataset(df)
    assert profile.columns["customer_id"].column_type == "identifier"
    assert not profile.columns["customer_id"].numeric


def test_numeric_column_gets_stats_and_distribution():
    df = make_df()
    profile = learn_dataset(df)
    income = profile.columns["income"]
    assert income.column_type == "numeric"
    assert income.numeric["distribution"] is not None
    assert income.numeric["distribution"]["family"] in {
        "normal", "lognormal", "uniform", "exponential", "gamma", "beta"
    }
    assert np.isfinite(income.numeric["distribution"]["aic"])
    assert income.numeric["distribution"]["params"]  # params were learned


def test_low_cardinality_numeric_becomes_categorical():
    df = make_df()
    profile = learn_dataset(df)
    assert profile.columns["score"].column_type == "categorical"


def test_categorical_probabilities_sum_to_one():
    df = make_df()
    profile = learn_dataset(df)
    city = profile.columns["city"]
    probs = sum(city.categorical["probabilities"].values())
    assert abs(probs - 1.0) < 1e-9


def test_boolean_probability():
    df = make_df()
    profile = learn_dataset(df)
    is_active = profile.columns["is_active"]
    assert 0.0 <= is_active.boolean["p_true"] <= 1.0


def test_datetime_range():
    df = make_df()
    profile = learn_dataset(df)
    dates = profile.columns["signup_date"]
    assert dates.datetime["min_epoch"] <= dates.datetime["max_epoch"]


def test_missing_values_recorded():
    df = make_df()
    df.loc[df.index[:20], "income"] = np.nan
    profile = learn_dataset(df)
    assert profile.columns["income"].missing_fraction == pytest.approx(20 / 500)


def test_profile_saves_and_loads(tmp_path):
    df = make_df()
    profile = learn_dataset(df, dataset_name="test")
    path = tmp_path / "profile.json"
    profile.save(path)
    loaded = pd.read_json(path, typ="series")  # file exists and is valid JSON
    assert "columns" in loaded.index


def test_high_cardinality_continuous_numeric_is_not_identifier():
    """Income-like continuous data must stay numeric (high uniqueness, non-integer)."""
    df = make_df()
    profile = learn_dataset(df)
    assert profile.columns["income"].column_type == "numeric"


def test_high_cardinality_integer_column_is_identifier():
    """Integer-like unique columns (e.g. row indices) are identifiers."""
    df = make_df()
    df["row_index"] = np.arange(1, len(df) + 1) * 1000003  # unique ints
    profile = learn_dataset(df)
    assert profile.columns["row_index"].column_type == "identifier"


def test_integer_valued_non_sequential_stays_numeric():
    """Income-like integer-valued but shuffled data is numeric, not identifier."""
    df = make_df()
    df["income"] = df["income"].round()  # whole numbers, shuffled
    profile = learn_dataset(df)
    assert profile.columns["income"].column_type == "numeric"


def test_learn_column_returns_profile():
    series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
    profile = learn_column(series, "ages")
    assert profile.column_type == "numeric"
    assert profile.numeric["mean"] == pytest.approx(6.5)
