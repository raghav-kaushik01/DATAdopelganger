"""
Module 3 — Synthetic Generation Engine

Generates artificial records that look and behave like the real population,
using:
  - the per-column distributions learned by Module 1,
  - the dependencies learned by Module 2.

How generation works:
  - numeric columns (without a categorical dependency): sampled jointly from a
    Gaussian Copula (multivariate normal with the learned correlation matrix,
    then transformed back through each column's fitted distribution).
  - numeric columns with a categorical dependency: sampled from a normal with
    the mean/std learned for the sampled category.
  - categorical columns: sampled from their marginal probabilities, or from
    P(col | partner) when a dependency exists.
  - booleans: sampled from P(True), or conditioned on a partner.
  - datetime: uniform within the observed range.
  - identifiers: fresh unique values (no real data is ever exposed).
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd
from scipy import stats

from .schema import DatasetProfile

FAMILY_TO_SCIPY = {
    "normal": "norm",
    "lognormal": "lognorm",
    "uniform": "uniform",
    "exponential": "expon",
    "gamma": "gamma",
    "beta": "beta",
}


class SyntheticGenerator:
    """Generates synthetic records from a learned profile + dependencies."""

    def __init__(self, profile: DatasetProfile, dependencies: dict, seed: int = 42):
        self.profile = profile
        self.dependencies = dependencies
        self.rng = np.random.default_rng(seed)

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def generate(self, n: int) -> pd.DataFrame:
        """Generate `n` synthetic records with the same columns as the original."""
        if n <= 0:
            raise ValueError("n must be positive")

        cols = self.profile.columns
        data: Dict[str, np.ndarray] = {}

        # 1. categorical + boolean columns first (other columns may depend on
        #    them) — generated in dependency order so a column's partner is
        #    always already sampled.
        for col in self._dependency_order(cols):
            p = cols[col]
            if p.column_type == "categorical":
                data[col] = self._sample_categorical(col, n, data)
            elif p.column_type == "boolean":
                data[col] = self._sample_boolean(col, n, data)

        # 2. numeric columns: copula for independent ones, conditional for tied ones
        cat_num_deps = self.dependencies.get("cat_num_dependencies", {})
        conditioned = [c for c in cols if cols[c].column_type == "numeric" and c in cat_num_deps]
        copula_cols = [c for c in cols if cols[c].column_type == "numeric" and c not in conditioned]
        data.update(self._sample_numerics_copula(copula_cols, n))
        for col in conditioned:
            data[col] = self._sample_numeric_conditional(col, n, data)

        # 3. datetime columns
        for col in cols:
            if cols[col].column_type == "datetime":
                data[col] = self._sample_datetime(col, n)

        # 4. identifier columns (fresh values, never copied from real data)
        for col in cols:
            if cols[col].column_type == "identifier":
                data[col] = self._sample_identifier(col, n)

        return pd.DataFrame(data)[list(cols.keys())]

    def _dependency_order(self, cols) -> List[str]:
        """Order categorical/boolean columns so partners come before dependents.

        Kahn's topological sort. When a dependency cycle makes progress
        impossible, break the tie by placing the column with the FEWEST
        unplaced partners first (its unplaced partners will simply be skipped
        at sampling time, which loses the least information). Ties are broken
        by original column order for determinism.
        """
        deps = self.dependencies.get("cat_cat_dependencies", {})

        def partners_of(col: str) -> List[str]:
            return [d["partner"] for d in deps.get(col, {}).get("partners", [])]

        remaining = [c for c in cols if cols[c].column_type in ("categorical", "boolean")]
        ordered: List[str] = []
        placed = set()

        while remaining:
            ready = [
                c for c in remaining
                if all(p in placed for p in partners_of(c))
            ]
            if ready:
                for col in ready:
                    ordered.append(col)
                    placed.add(col)
                    remaining.remove(col)
            else:
                # cycle: place the column with the fewest unplaced partners
                best = min(
                    remaining,
                    key=lambda c: (
                        sum(1 for p in partners_of(c) if p not in placed),
                        remaining.index(c),
                    ),
                )
                ordered.append(best)
                placed.add(best)
                remaining.remove(best)
        return ordered

    # ------------------------------------------------------------------
    # numeric sampling
    # ------------------------------------------------------------------
    def _copula_matrix(self, cols: List[str]) -> np.ndarray:
        """Build a valid positive-definite correlation matrix for `cols`."""
        if not cols:
            return np.empty((0, 0))
        k = len(cols)
        mat = np.eye(k)
        corr = self.dependencies.get("numeric_correlation", {})
        for i, a in enumerate(cols):
            for j, b in enumerate(cols):
                if i != j and b in corr.get(a, {}):
                    mat[i, j] = corr[a][b]
        # Make it a valid correlation matrix (symmetric, PD).
        mat = (mat + mat.T) / 2
        w, V = np.linalg.eigh(mat)
        w = np.clip(w, 1e-8, None)
        mat = (V * w) @ V.T
        d = np.sqrt(np.diag(mat))
        mat = mat / np.outer(d, d)
        np.fill_diagonal(mat, 1.0)
        return mat

    def _sample_numerics_copula(self, cols: List[str], n: int) -> Dict[str, np.ndarray]:
        """Sample several numeric columns together, preserving their correlations."""
        if not cols:
            return {}
        mat = self._copula_matrix(cols)
        z = self.rng.multivariate_normal(np.zeros(len(cols)), mat, size=n)

        out: Dict[str, np.ndarray] = {}
        for i, col in enumerate(cols):
            p = self.profile.columns[col].numeric
            dist = p.get("distribution")
            u = stats.norm.cdf(z[:, i])

            if dist is None:
                lo, hi = p["min"], p["max"]
                vals = self.rng.uniform(lo, hi, n) if hi > lo else np.full(n, lo)
            else:
                d = getattr(stats, FAMILY_TO_SCIPY[dist["family"]])
                vals = d.ppf(u, *dist["params"])

            vals = np.clip(vals, p["min"], p["max"])
            if p.get("is_integer"):
                vals = np.round(vals)
            out[col] = vals
        return out

    def _sample_numeric_conditional(self, col: str, n: int, data: dict) -> np.ndarray:
        """Sample a numeric column conditioned on a categorical partner."""
        dep = self.dependencies["cat_num_dependencies"][col]
        partner = dep["partner"]
        stats_by_cat = dep["conditional_stats"]
        partner_vals = data[partner]
        col_profile = self.profile.columns[col].numeric

        out = np.empty(n, dtype=float)
        for i, val in enumerate(partner_vals):
            s = stats_by_cat.get(str(val))
            if s is None:
                s = {"mean": col_profile["mean"], "std": col_profile["std"]}
            mean = float(s["mean"])
            std = max(float(s["std"]), 1e-6)
            out[i] = self.rng.normal(mean, std)

        out = np.clip(out, col_profile["min"], col_profile["max"])
        if col_profile.get("is_integer"):
            out = np.round(out)
        return out

    # ------------------------------------------------------------------
    # categorical / boolean sampling
    # ------------------------------------------------------------------
    def _partner_evidence(self, col: str, data: dict) -> list:
        """Collect conditional-distribution evidence from every dependency
        partner of `col` that has already been generated.

        When a column has several partners (e.g. churned depends on both
        is_active and satisfaction), we combine their conditional
        distributions, weighted by association strength (Cramer's V), so no
        learned relationship is discarded.
        """
        entry = self.dependencies.get("cat_cat_dependencies", {}).get(col)
        if not entry:
            return []
        evidence = []
        for dep in entry["partners"]:
            if dep["partner"] in data:
                evidence.append((dep["cramers_v"], dep["conditional_probabilities"],
                                 data[dep["partner"]]))
        return evidence

    def _sample_categorical(self, col: str, n: int, data: dict) -> np.ndarray:
        p = self.profile.columns[col].categorical
        probs = p["probabilities"]
        cats = list(probs.keys())
        marginal = np.array([probs[c] for c in cats], dtype=float)

        evidence = self._partner_evidence(col, data)
        if not evidence:
            return self.rng.choice(cats, size=n, p=marginal)

        weights = np.array([w for w, _, _ in evidence], dtype=float)
        weights = weights / weights.sum()

        out = np.empty(n, dtype=object)
        for i in range(n):
            # weighted combination of each partner's conditional distribution
            combined = marginal.copy()
            total_weight = 0.0
            for w, cond, partner_vals in evidence:
                probs_i = cond.get(str(partner_vals[i]))
                if probs_i:
                    vec = np.array([probs_i.get(c, 0.0) for c in cats], dtype=float)
                    s = vec.sum()
                    if s > 0:
                        vec = vec / s
                        combined += w * vec
                        total_weight += w
            if total_weight > 0:
                combined = combined / combined.sum()
            out[i] = self.rng.choice(cats, p=combined)
        return out

    def _sample_boolean(self, col: str, n: int, data: dict) -> np.ndarray:
        p = self.profile.columns[col].boolean
        p_true_base = p["p_true"]

        evidence = self._partner_evidence(col, data)
        if not evidence:
            return self.rng.random(n) < p_true_base

        weights = np.array([w for w, _, _ in evidence], dtype=float)
        weights = weights / weights.sum()

        out = np.empty(n, dtype=bool)
        for i in range(n):
            # Weighted blend of each partner's P(True | partner value).
            # Partners whose value is missing from the table contribute
            # nothing and are excluded; if none contribute, use the marginal.
            combined = 0.0
            total_weight = 0.0
            for w, cond, partner_vals in evidence:
                probs_i = cond.get(str(partner_vals[i]))
                if probs_i:
                    combined += w * probs_i.get("True", 0.0)
                    total_weight += w
            if total_weight > 0:
                combined /= total_weight
            else:
                combined = p_true_base
            out[i] = self.rng.random() < combined
        return out

    # ------------------------------------------------------------------
    # datetime / identifier sampling
    # ------------------------------------------------------------------
    def _sample_datetime(self, col: str, n: int) -> pd.Series:
        d = self.profile.columns[col].datetime
        lo, hi = d.get("min_epoch"), d.get("max_epoch")
        if lo is None or hi is None or hi <= lo:
            return pd.Series(pd.NaT, index=range(n))
        epochs = self.rng.integers(lo, hi, n)
        return pd.to_datetime(epochs, unit="s")

    def _sample_identifier(self, col: str, n: int) -> np.ndarray:
        p = self.profile.columns[col]
        ident = p.identifier
        if ident and ident.get("max") is not None:
            # Start beyond the observed real maximum: synthetic IDs never
            # collide with real ones.
            start = int(np.floor(ident["max"])) + 1
            return np.arange(start, start + n)
        return np.arange(1, n + 1)
