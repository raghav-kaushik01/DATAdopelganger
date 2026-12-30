"""
Column classification heuristics.

Stage 1 (Data Intelligence Engine) already does automatic column classification
for reporting. This classifier serves Module 1's purpose: deciding how to *learn*
and later *generate* a column. The rules are intentionally simple and explainable.

Rules (applied in order):
  1. bool dtype                        -> boolean
  2. datetime dtype                    -> datetime
  3. name looks like an identifier     -> identifier   (e.g. customer_id, order_id)
  4. numeric dtype:
       - very few unique values        -> categorical  (e.g. a 1-5 score: exact frequencies matter)
       - almost every value unique     -> identifier   (e.g. a row index)
       - otherwise                      -> numeric
  5. object/string dtype:
       - mostly parseable as dates     -> datetime
       - only true/false-like values   -> boolean
       - almost every value unique     -> identifier
       - otherwise                      -> categorical
"""

from __future__ import annotations

import re
import warnings

import numpy as np
import pandas as pd

# Matches customer_id, id, order-id, zip_code, index, uuid, ... (word-boundary aware)
ID_NAME_PATTERN = re.compile(r"(^|[_\s])(id|ids|uuid|guid|index|code)(s)?([_\s]|$)", re.IGNORECASE)

BOOL_LIKE_VALUES = {"true", "false", "yes", "no", "y", "n", "t", "f", "1", "0"}

# A numeric column with at most this many distinct values is treated as
# categorical: for generation it is safer to reproduce the exact frequencies
# than to fit a continuous distribution to a handful of integers.
LOW_CARDINAL_NUMERIC_MAX = 6


def classify_column(series: pd.Series, name: str = "") -> str:
    """Return the column type for `series` (see module docstring for the rules)."""

    # 1. boolean dtype
    if pd.api.types.is_bool_dtype(series):
        return "boolean"

    # 2. datetime dtype
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    n = len(series)
    n_unique = series.nunique(dropna=True)

    # 3. name-based identifier hint
    if name and ID_NAME_PATTERN.search(name):
        return "identifier"

    # 4. numeric dtype
    if pd.api.types.is_numeric_dtype(series):
        if n_unique <= LOW_CARDINAL_NUMERIC_MAX and n > LOW_CARDINAL_NUMERIC_MAX:
            return "categorical"
        # High uniqueness + integer-like values suggests an identifier, but only
        # when the values are *sequential* (real IDs like 100001, 100002, ...) or
        # the name says so. Integer-valued continuous data (income rounded to
        # whole numbers, prices) is shuffled, not sequential -> stays numeric.
        if n >= 100 and n_unique > 0.9 * n:
            values = series.dropna().to_numpy(dtype=float)
            if np.all(np.equal(np.mod(values, 1), 0)):
                ordered = np.sort(values)
                diffs = np.unique(np.round(np.diff(ordered), 6))
                if len(diffs) == 1:  # constant step => sequential ID
                    return "identifier"
        return "numeric"

    # 5. object / string dtype
    if series.dtype == object or pd.api.types.is_string_dtype(series):
        # 5a. mostly parseable as dates?
        sample = series.dropna().astype(str).head(200)
        if len(sample) > 0:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().mean() >= 0.8:
                return "datetime"

        # 5b. boolean-like values?
        lowered = series.dropna().astype(str).str.lower()
        if len(lowered) > 0 and set(lowered.unique()) <= BOOL_LIKE_VALUES:
            return "boolean"

        # 5c. almost every value unique -> identifier
        if n >= 10 and n_unique > 0.9 * n:
            return "identifier"

        return "categorical"

    # fallback
    return "categorical"
