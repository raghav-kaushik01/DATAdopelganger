"""
Module 1 — Statistical Learning Engine

Given a dataset (a pandas DataFrame), learn the statistical behaviour of every
column: distributions, probabilities, ranges. The output is a DatasetProfile:
a complete, serializable description of how the population behaves.

Pipeline:
    DataFrame -> classify columns -> learn each column -> DatasetProfile

What we learn per column type:
    - numeric     : summary stats (mean, std, min/max, quartiles, skew) and the
                    best-fitting probability distribution (normal / lognormal /
                    uniform / exponential / gamma / beta) chosen by AIC.
                    Stored as (family, params) so Module 3 can sample directly.
    - categorical : value frequencies -> probabilities, plus entropy and mode.
    - datetime    : min/max range (converted to epoch seconds for generation).
    - boolean     : probability of True.
    - identifier  : nothing learned (excluded from generation).

Why AIC? It balances fit quality against model complexity: a distribution with
more parameters is penalised unless it truly fits better. This avoids
overfitting a distribution family to a small dataset.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from .column_classifier import classify_column
from .schema import ColumnProfile, DatasetProfile

# Distribution families we consider for numeric columns.
# Each entry: (family name, scipy frozen distribution factory, parameter count)
# Parameter count matters for AIC (it penalises more complex models).
CANDIDATE_DISTRIBUTIONS: List[Tuple[str, str, int]] = [
    ("normal", "norm", 2),
    ("lognormal", "lognorm", 3),
    ("uniform", "uniform", 2),
    ("exponential", "expon", 2),
    ("gamma", "gamma", 3),
    ("beta", "beta", 4),
]

# Minimum sample size before attempting distribution fitting.
MIN_FIT_SAMPLE = 30


def _numeric_stats(values: pd.Series) -> Dict[str, Any]:
    """Descriptive statistics for a numeric column."""
    clean = values.dropna()
    return {
        "count": int(values.count()),
        "mean": float(values.mean()),
        "std": float(values.std()),
        "min": float(values.min()),
        "max": float(values.max()),
        "q1": float(values.quantile(0.25)),
        "median": float(values.quantile(0.50)),
        "q3": float(values.quantile(0.75)),
        "skew": float(stats.skew(values)),
        "kurtosis": float(stats.kurtosis(values)),
        # True when every observed value is a whole number (e.g. age, count).
        # Module 3 uses this to round sampled values back to integers.
        "is_integer": bool(np.all(np.equal(np.mod(clean, 1), 0))) if len(clean) else False,
    }


def _fit_distribution(values: np.ndarray) -> Optional[Dict[str, Any]]:
    """
    Fit candidate distributions to `values` and return the best one by AIC.

    AIC = 2k - 2*log(L), where k = number of parameters, L = max likelihood.
    Lower AIC = better fit penalised for complexity.

    Returns {"family": ..., "params": [...], "aic": ..., "log_likelihood": ...}
    or None if the sample is too small.
    """
    values = values[~np.isnan(values)]
    if len(values) < MIN_FIT_SAMPLE:
        return None

    # Clip extreme outliers for fitting stability (keep the true range for stats).
    lower, upper = np.percentile(values, [0.5, 99.5])
    fit_values = np.clip(values, lower, upper)

    best = None
    for family, scipy_name, k in CANDIDATE_DISTRIBUTIONS:
        dist = getattr(stats, scipy_name)
        try:
            # MLE fit; disallow loc/scale shifts that break the support
            # (e.g. lognormal must stay strictly positive).
            if family == "lognormal" and np.any(fit_values <= 0):
                continue
            if family == "beta" and not (np.all(fit_values >= 0) and np.all(fit_values <= 1)):
                continue
            params = dist.fit(fit_values)
            log_likelihood = float(dist.logpdf(fit_values, *params).sum())
            aic = 2 * k - 2 * log_likelihood
            candidate = {"family": family, "params": [float(p) for p in params],
                         "aic": float(aic), "log_likelihood": log_likelihood}
            if best is None or candidate["aic"] < best["aic"]:
                best = candidate
        except (ValueError, FloatingPointError, RuntimeError):
            # Family not applicable / fit failed -> skip it.
            continue

    return best


def _learn_numeric(series: pd.Series) -> Dict[str, Any]:
    result = _numeric_stats(series)
    distribution = _fit_distribution(series.to_numpy(dtype=float))
    if distribution is None:
        result["distribution"] = None
        result["note"] = "sample too small for distribution fitting"
    else:
        result["distribution"] = distribution
    return result


def _learn_categorical(series: pd.Series) -> Dict[str, Any]:
    """Learn category frequencies -> probabilities."""
    counts = series.value_counts(dropna=True)
    total = counts.sum()
    probabilities = {str(k): float(v / total) for k, v in counts.items()}

    # Entropy (0 = one category always, log2(k) = perfectly uniform).
    probs = np.array(list(probabilities.values()), dtype=float)
    entropy = float(-(probs * np.log2(probs)).sum()) if len(probs) > 0 else 0.0

    return {
        "n_categories": int(len(counts)),
        "mode": str(counts.index[0]) if len(counts) else None,
        "max_probability": float(counts.iloc[0] / total) if total > 0 else 0.0,
        "probabilities": probabilities,
        "entropy": entropy,
    }


def _learn_datetime(series: pd.Series) -> Dict[str, Any]:
    """Learn the observed time range (stored in epoch seconds)."""
    dt = pd.to_datetime(series, errors="coerce").dropna()
    if dt.empty:
        return {"min_epoch": None, "max_epoch": None, "note": "no valid dates"}
    epoch_ns = dt.astype("int64")
    return {
        "min_epoch": int(epoch_ns.min() // 10**9),
        "max_epoch": int(epoch_ns.max() // 10**9),
        "n_valid": int(len(dt)),
    }


def _learn_boolean(series: pd.Series) -> Dict[str, Any]:
    """Learn P(True)."""
    values = series.dropna()
    true_mask = values.astype(str).str.lower().isin({"true", "yes", "y", "t", "1"})
    p_true = float(true_mask.mean()) if len(values) else 0.0
    return {"p_true": p_true, "count": int(len(values))}


def learn_column(series: pd.Series, name: str) -> ColumnProfile:
    """Learn everything about one column and return its profile."""
    col_type = classify_column(series, name)
    missing_fraction = float(series.isna().mean())
    n_unique = int(series.nunique(dropna=True))

    profile = ColumnProfile(
        name=name,
        column_type=col_type,
        missing_fraction=missing_fraction,
        n_unique=n_unique,
    )

    if col_type == "numeric":
        profile.numeric = _learn_numeric(series)
    elif col_type == "categorical":
        profile.categorical = _learn_categorical(series)
    elif col_type == "datetime":
        profile.datetime = _learn_datetime(series)
    elif col_type == "boolean":
        profile.boolean = _learn_boolean(series)
    elif col_type == "identifier":
        # Record only aggregate range info: Module 3 uses it to fabricate
        # IDs that start beyond the observed maximum, so synthetic IDs never
        # collide with real ones. No individual values are stored.
        values = series.dropna()
        if len(values) > 0:
            profile.identifier = {
                "min": float(values.min()),
                "max": float(values.max()),
                "is_integer": bool(np.all(np.equal(np.mod(values.to_numpy(dtype=float), 1), 0))),
            }
        profile.notes.append("identifier column - excluded from synthetic generation")

    if missing_fraction > 0:
        profile.notes.append(f"{missing_fraction:.1%} missing values")

    return profile


def learn_dataset(df: pd.DataFrame, dataset_name: str = "dataset") -> DatasetProfile:
    """
    Learn the statistical profile of an entire DataFrame.

    Args:
        df: the raw dataset (e.g. loaded from an uploaded CSV).
        dataset_name: label used in the output profile.

    Returns:
        DatasetProfile: one ColumnProfile per column, plus metadata.
    """
    columns = {col: learn_column(df[col], col) for col in df.columns}
    return DatasetProfile(
        dataset_name=dataset_name,
        n_rows=int(df.shape[0]),
        n_columns=int(df.shape[1]),
        columns=columns,
        missing_overall=float(df.isna().mean().mean()) if df.size else 0.0,
        generated_at=pd.Timestamp.now().isoformat(),
    )
