"""Tests for Module 3 — Synthetic Generation Engine.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from population.learner import learn_dataset
from population.dependencies import learn_dependencies
from population.generator import SyntheticGenerator


def make_generator(seed: int = 5):
    from tests.test_dependencies import make_dep_df
    df = make_dep_df()
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    return SyntheticGenerator(profile, deps, seed=seed), df, profile


def test_generate_shape_and_columns():
    gen, df, _ = make_generator()
    out = gen.generate(100)
    assert out.shape[0] == 100
    assert list(out.columns) == list(df.columns)


def test_generate_deterministic_with_seed():
    gen1, _, _ = make_generator(seed=42)
    gen2, _, _ = make_generator(seed=42)
    assert gen1.generate(50).equals(gen2.generate(50))


def test_generate_positive_count_required():
    gen, _, _ = make_generator()
    try:
        gen.generate(0)
        assert False, "should have raised"
    except ValueError:
        pass


def test_numeric_values_within_observed_range():
    gen, df, _ = make_generator()
    out = gen.generate(500)
    for col in ["x", "y", "num"]:
        assert out[col].min() >= df[col].min() - 1e-9
        assert out[col].max() <= df[col].max() + 1e-9


def test_categorical_values_from_observed_set():
    gen, df, _ = make_generator()
    out = gen.generate(500)
    for col in ["cat_a", "cat_b", "cat_c"]:
        real_values = set(df[col].dropna().astype(str))
        synth_values = set(out[col].astype(str))
        assert synth_values <= real_values


def test_identifier_is_unique_and_fresh():
    gen, df, _ = make_generator()
    out = gen.generate(200)
    assert out["id"].is_unique
    # fresh values never reused from the real dataset
    assert not set(out["id"]) & set(df["id"])


def test_numeric_correlation_preserved():
    gen, df, _ = make_generator()
    out = gen.generate(800)
    r_corr = df["x"].corr(df["y"])
    s_corr = out["x"].corr(out["y"])
    # the copula should reproduce the positive correlation
    assert s_corr > 0.5
    assert abs(s_corr - r_corr) < 0.2


def test_cat_num_conditional_sampling():
    gen, _, _ = make_generator()
    out = gen.generate(800)
    low = out.loc[out["cat_c"] == "low", "num"]
    high = out.loc[out["cat_c"] == "high", "num"]
    # the conditional means should be clearly separated
    assert abs(low.mean() - high.mean()) > 15


def test_integer_columns_are_integers():
    """A whole-number numeric column should stay whole-number in generation."""
    rng = np.random.default_rng(3)
    df = pd.DataFrame({
        "id": np.arange(1, 201),
        "age": rng.integers(18, 80, 200),
        "score": rng.choice([1, 2, 3, 4, 5], 200),
    })
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    gen = SyntheticGenerator(profile, deps, seed=1)
    out = gen.generate(100)
    assert np.all(out["age"] == out["age"].round())
