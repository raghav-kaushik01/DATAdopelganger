"""Tests for Module 5 — Export Engine.

Run:  python -m pytest tests/ -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from population.learner import learn_dataset
from population.dependencies import learn_dependencies
from population.generator import SyntheticGenerator
from population.exporter import export_dataset, generate_and_export


def make_generator():
    rng = np.random.default_rng(21)
    df = pd.DataFrame({
        "id": np.arange(1, 301),
        "age": rng.integers(18, 80, 300),
        "city": rng.choice(["Delhi", "Mumbai"], 300, p=[0.6, 0.4]),
    })
    profile = learn_dataset(df, dataset_name="test")
    deps = learn_dependencies(df, profile)
    return SyntheticGenerator(profile, deps, seed=8)


def test_csv_export_roundtrip(tmp_path):
    gen = make_generator()
    df = gen.generate(200)
    path = export_dataset(df, str(tmp_path / "out.csv"), "csv")
    loaded = pd.read_csv(path)
    assert len(loaded) == 200
    assert list(loaded.columns) == list(df.columns)


def test_parquet_export_roundtrip(tmp_path):
    gen = make_generator()
    df = gen.generate(200)
    try:
        import pyarrow  # noqa: F401
    except ImportError:
        pytest.skip("pyarrow not installed")
    path = export_dataset(df, str(tmp_path / "out.parquet"), "parquet")
    loaded = pd.read_parquet(path)
    assert len(loaded) == 200
    assert list(loaded.columns) == list(df.columns)


def test_invalid_format_raises(tmp_path):
    gen = make_generator()
    df = gen.generate(50)
    try:
        export_dataset(df, str(tmp_path / "out.xlsx"), "xlsx")
        assert False, "should have raised"
    except ValueError:
        pass


def test_generate_and_export_no_conditions(tmp_path):
    gen = make_generator()
    df, path = generate_and_export(gen, 100, str(tmp_path / "full.csv"), "csv")
    assert len(df) == 100
    assert pd.read_csv(path).shape[0] == 100


def test_generate_and_export_with_conditions(tmp_path):
    gen = make_generator()
    df, path = generate_and_export(
        gen, 50, str(tmp_path / "delhi.csv"), "csv",
        conditions={"city": "Delhi"},
    )
    assert len(df) == 50
    loaded = pd.read_csv(path)
    assert (loaded["city"] == "Delhi").all()
