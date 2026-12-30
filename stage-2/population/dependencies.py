"""
Module 2 — Dependency Learning

Learns relationships between columns so generated records are internally
coherent (e.g. a "high-income" person should not have a "student" lifestyle).

Three kinds of dependencies are learned:
  1. numeric ↔ numeric : correlation matrix on Gaussian-rank-transformed data.
                         This is what the Gaussian Copula uses in Module 3.
  2. categorical ↔ categorical : chi-square association + Cramer's V, plus
                         conditional probabilities P(col | partner) for the
                         strongest partner.
  3. categorical ↔ numeric : one-way ANOVA, plus the numeric's mean/std
                         within each category (used to generate the numeric
                         conditioned on the category).
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from scipy import stats

from .schema import DatasetProfile

# Notable-association thresholds.
# Cramer's V of 0.10 is the standard "weak but real" cutoff: with large
# datasets the p-value alone is meaningless (almost everything is significant),
# so the effect size is what guards against noise. A stricter 0.15 would drop
# real but diluted links (e.g. churned vs satisfaction, V~0.14, where churn
# rate ranges from 0% to 80% across satisfaction levels).
CAT_CAT_V_THRESHOLD = 0.10
CAT_CAT_P_THRESHOLD = 0.05   # chi-square p-value
CAT_NUM_P_THRESHOLD = 0.05   # ANOVA p-value


def _gaussian_rank_transform(series: pd.Series) -> np.ndarray:
    """Map values to standard-normal scores using their ranks.

    The Gaussian Copula assumes normal marginals; the rank transform turns any
    skewed column into (approximately) normal data, which is the standard way
    to apply a copula to real-world data. Missing values are kept as NaN so
    the output length always matches the input.
    """
    values = series.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    mask = ~np.isnan(values)
    if mask.sum() >= 3:
        ranks = stats.rankdata(values[mask])
        out[mask] = stats.norm.ppf(ranks / (mask.sum() + 1))
    return out


def _cramers_v(table: pd.DataFrame) -> float:
    """Cramer's V: a correlation-like measure (0..1) for two categorical columns."""
    chi2, _, dof, _ = stats.chi2_contingency(table)
    n = table.values.sum()
    if n == 0 or dof == 0:
        return 0.0
    return float(np.sqrt(chi2 / (n * dof)))


def _conditional_probabilities(df: pd.DataFrame, col: str, partner: str) -> Dict[str, Dict[str, float]]:
    """P(col = value | partner = partner_value) for every partner value."""
    table = pd.crosstab(df[partner].dropna(), df[col].dropna())
    result: Dict[str, Dict[str, float]] = {}
    for partner_val, row in table.iterrows():
        total = row.sum()
        if total == 0:
            continue
        result[str(partner_val)] = {str(v): float(c / total) for v, c in row.items()}
    return result


def _best_cat_partners(
    df: pd.DataFrame, col: str, candidates: List[str], k: int = 3
) -> List[dict]:
    """Return the top-k strongest significant categorical dependencies for `col`.

    Keeping multiple partners (not just the strongest) matters: a column can
    have several meaningful links (e.g. churned depends on is_active AND
    satisfaction), and storing only the single best one would lose the others.
    """
    found = []
    for partner in candidates:
        table = pd.crosstab(df[col].dropna(), df[partner].dropna())
        if table.shape[0] < 2 or table.shape[1] < 2:
            continue
        chi2, p_value, _, _ = stats.chi2_contingency(table)
        if p_value >= CAT_CAT_P_THRESHOLD:
            continue
        v = _cramers_v(table)
        if v < CAT_CAT_V_THRESHOLD:
            continue
        found.append({
            "partner": partner,
            "cramers_v": v,
            "chi2": float(chi2),
            "p_value": float(p_value),
            "conditional_probabilities": _conditional_probabilities(df, col, partner),
        })
    found.sort(key=lambda d: d["cramers_v"], reverse=True)
    return found[:k]


def _anova_dependency(df: pd.DataFrame, num_col: str, cat_col: str) -> Optional[dict]:
    """If the numeric differs significantly across categories, learn its
    conditional mean/std per category."""
    groups = [g[num_col].dropna().to_numpy(dtype=float) for _, g in df.groupby(cat_col)]
    groups = [g for g in groups if len(g) >= 2]
    if len(groups) < 2:
        return None
    f_stat, p_value = stats.f_oneway(*groups)
    if p_value >= CAT_NUM_P_THRESHOLD:
        return None
    conditional: Dict[str, dict] = {}
    for cat_val, group in df.groupby(cat_col):
        vals = group[num_col].dropna().to_numpy(dtype=float)
        if len(vals) == 0:
            continue
        conditional[str(cat_val)] = {
            "mean": float(vals.mean()),
            "std": float(vals.std()) if len(vals) > 1 else 0.0,
            "count": int(len(vals)),
        }
    return {
        "partner": cat_col,
        "f_statistic": float(f_stat),
        "p_value": float(p_value),
        "conditional_stats": conditional,
    }


def learn_dependencies(df: pd.DataFrame, profile: DatasetProfile) -> dict:
    """Learn all dependencies between columns.

    Args:
        df: the original dataset.
        profile: the DatasetProfile learned by Module 1.

    Returns:
        A JSON-friendly dict with:
          - numeric_correlation     : copula correlation matrix for numerics
          - cat_cat_dependencies    : P(column | partner) for categorical pairs
          - cat_num_dependencies    : conditional mean/std for numerics
    """
    columns = profile.columns
    numeric_cols = [c for c, p in columns.items() if p.column_type == "numeric"]
    cat_pool = [c for c, p in columns.items() if p.column_type in ("categorical", "boolean")]

    # --- numeric <-> numeric correlation (used by the copula) ---
    numeric_correlation: Dict[str, Dict[str, float]] = {}
    varying = [
        c for c in numeric_cols
        if len(df[c].dropna()) >= 3 and df[c].dropna().std() > 0
    ]
    if len(varying) >= 2:
        transformed = pd.DataFrame({c: _gaussian_rank_transform(df[c]) for c in varying})
        corr = transformed.corr()
        for a in varying:
            numeric_correlation[a] = {
                b: round(float(corr.loc[a, b]), 4)
                for b in varying if b != a
            }

    # --- categorical <-> categorical (top-k partners per column) ---
    # Mutual pairs (A -> B and B -> A) are kept as-is: the generation-order
    # algorithm in Module 3 handles cycles by placing columns with the fewest
    # unplaced partners first, and the generator simply skips partners that
    # have not been generated yet. Resolving mutual pairs here would require
    # picking a direction, but Cramer's V is symmetric so there is no
    # principled way to choose — keeping both edges loses nothing.
    cat_cat_dependencies: Dict[str, dict] = {}
    for col in cat_pool:
        others = [c for c in cat_pool if c != col]
        partners = _best_cat_partners(df, col, others)
        if partners:
            cat_cat_dependencies[col] = {"partners": partners}

    # --- categorical <-> numeric ---
    cat_num_dependencies: Dict[str, dict] = {}
    for num_col in numeric_cols:
        best = None
        for cat_col in cat_pool:
            dep = _anova_dependency(df, num_col, cat_col)
            if dep and (best is None or dep["f_statistic"] > best["f_statistic"]):
                best = dep
        if best:
            cat_num_dependencies[num_col] = best

    return {
        "numeric_columns": numeric_cols,
        "numeric_correlation": numeric_correlation,
        "categorical_columns": cat_pool,
        "cat_cat_dependencies": cat_cat_dependencies,
        "cat_num_dependencies": cat_num_dependencies,
    }
