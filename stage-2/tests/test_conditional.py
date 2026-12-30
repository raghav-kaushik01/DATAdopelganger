"""Tests for Module 4 — Conditional Generation.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from population.learner import learn_dataset
from population.dependencies import learn_dependencies
from population.generator import SyntheticGenerator
from population.conditional import generate_conditional


def make_generator():
    rng = np.random.default_rng(9)
    n = 600
    df = pd.DataFrame({
        "id": np.arange(1, n + 1),
        "age": rng.integers(18, 80, n),
        "income": rng.lognormal(10, 0.5, n),
        "city": rng.choice(["Delhi", "Mumbai", "Bangalore"], n,
                           p=[0.4, 0.35, 0.25]),
        "satisfied": rng.random(n) < 0.7,
    })
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    return SyntheticGenerator(profile, deps, seed=3)


def test_categorical_condition():
    gen = make_generator()
    out = generate_conditional(gen, 200, {"city": "Delhi"})
    assert len(out) == 200
    assert (out["city"] == "Delhi").all()


def test_numeric_range_condition():
    gen = make_generator()
    out = generate_conditional(gen, 200, {"age": {"min": 25, "max": 35}})
    assert len(out) == 200
    assert out["age"].between(25, 35).all()


def test_boolean_condition():
    gen = make_generator()
    out = generate_conditional(gen, 200, {"satisfied": True})
    assert len(out) == 200
    assert out["satisfied"].all()


def test_combined_conditions():
    gen = make_generator()
    out = generate_conditional(
        gen, 300,
        {"city": "Delhi", "age": {"min": 30, "max": 45}},
    )
    assert len(out) == 300
    assert (out["city"] == "Delhi").all()
    assert out["age"].between(30, 45).all()


def test_no_conditions_returns_full_population():
    gen = make_generator()
    out = generate_conditional(gen, 150, {})
    assert len(out) == 150


def test_unknown_column_raises():
    gen = make_generator()
    try:
        generate_conditional(gen, 100, {"not_a_column": "x"})
        assert False, "should have raised"
    except ValueError:
        pass


def test_invalid_numeric_condition_raises():
    gen = make_generator()
    try:
        generate_conditional(gen, 100, {"age": "twenty"})
        assert False, "should have raised"
    except ValueError:
        pass


def test_zero_count_raises():
    gen = make_generator()
    try:
        generate_conditional(gen, 0, {"city": "Delhi"})
        assert False, "should have raised"
    except ValueError:
        pass
