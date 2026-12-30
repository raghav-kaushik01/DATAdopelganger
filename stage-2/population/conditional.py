"""
Module 4 — Conditional Generation

Generates a synthetic population that satisfies user-specified conditions,
e.g. "customers aged 20-30" or "high-income customers in Delhi".

Implementation: rejection sampling — generate records in batches, keep only
those matching the conditions, repeat until enough records are collected.

Simple, correct, and honest about its trade-off: very rare conditions need
more generated records to find enough matches.
"""

from __future__ import annotations

import warnings
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from .generator import SyntheticGenerator


def _validate_conditions(generator: SyntheticGenerator, conditions: dict) -> None:
    """Check that all conditions reference real columns with valid formats."""
    for col, cond in conditions.items():
        if col not in generator.profile.columns:
            raise ValueError(f"Unknown column in conditions: '{col}'")
        p = generator.profile.columns[col]
        if p.column_type == "identifier":
            continue  # identifiers are not meaningful to filter on
        if p.column_type == "numeric":
            if not isinstance(cond, dict):
                raise ValueError(
                    f"Condition for numeric column '{col}' must be a dict, "
                    f"e.g. {{\"min\": 20, \"max\": 30}}"
                )
        elif p.column_type == "datetime":
            if not isinstance(cond, dict):
                raise ValueError(
                    f"Condition for datetime column '{col}' must be a dict, "
                    f"e.g. {{\"min\": '2023-01-01'}}"
                )
        # categorical / boolean conditions accept a plain value


def _match_mask(df: pd.DataFrame, conditions: dict, columns) -> np.ndarray:
    """Vectorised boolean mask: True for rows matching ALL conditions."""
    mask = np.ones(len(df), dtype=bool)
    for col, cond in conditions.items():
        if col not in columns:
            continue
        p = columns[col]
        values = df[col]
        if p.column_type == "numeric":
            if "min" in cond:
                mask &= (values >= cond["min"]).to_numpy()
            if "max" in cond:
                mask &= (values <= cond["max"]).to_numpy()
        elif p.column_type == "categorical":
            mask &= (values.astype(str) == str(cond)).to_numpy()
        elif p.column_type == "boolean":
            mask &= (values == bool(cond)).to_numpy()
        elif p.column_type == "datetime":
            ts = pd.to_datetime(values, errors="coerce")
            if "min" in cond:
                mask &= (ts >= pd.to_datetime(cond["min"])).to_numpy()
            if "max" in cond:
                mask &= (ts <= pd.to_datetime(cond["max"])).to_numpy()
        # identifiers: never filtered
    return mask


def generate_conditional(
    generator: SyntheticGenerator,
    count: int,
    conditions: Dict[str, Any],
    max_attempts: int = 10,
) -> pd.DataFrame:
    """Generate `count` synthetic records matching `conditions`.

    Args:
        generator: a configured SyntheticGenerator (Module 3).
        count: number of matching records wanted.
        conditions: {column: condition} where a categorical/boolean condition
            is a plain value ("Delhi", True) and a numeric/datetime condition
            is a dict like {"min": 20, "max": 30} or {"min": "2023-01-01"}.
        max_attempts: batches to try before giving up.

    Returns:
        A DataFrame with up to `count` matching records. If fewer could be
        found, a warning is issued.
    """
    if count <= 0:
        raise ValueError("count must be positive")
    _validate_conditions(generator, conditions)

    if not conditions:
        return generator.generate(count)

    collected: List[pd.DataFrame] = []
    batch_size = max(count * 5, 500)

    for _ in range(max_attempts):
        batch = generator.generate(batch_size)
        matched = batch[_match_mask(batch, conditions, generator.profile.columns)]
        if len(matched) > 0:
            collected.append(matched)
        if sum(len(c) for c in collected) >= count:
            break

    result = pd.concat(collected, ignore_index=True).head(count)
    if len(result) < count:
        warnings.warn(
            f"Only generated {len(result)}/{count} matching records after "
            f"{max_attempts} attempts. Try broader conditions or a larger count."
        )
    return result
