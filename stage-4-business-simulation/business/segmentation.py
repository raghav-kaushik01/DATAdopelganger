"""
Module 1 — Customer Segmentation Engine

Divides the synthetic population into meaningful customer groups, e.g.:
budget-conscious customers, high-spending customers, frequent buyers,
inactive customers, potential churners.

Techniques:
  - K-Means            : spherical clusters, fast, needs k
  - Hierarchical       : agglomerative clustering, no k needed upfront
  - DBSCAN             : density-based; finds outliers (noise) naturally

Each cluster is auto-labelled with a business-meaningful name based on the
cluster's average behaviour (income, spend, order frequency, churn risk).

Input:  a synthetic population DataFrame (from Stage 2).
Output: the population with a `segment` (cluster id) and `segment_label`
        (business name) column, plus a per-segment summary report.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler

# Features used for clustering (numeric, behaviourally meaningful).
SEGMENT_FEATURES = [
    "age", "income", "orders_per_month", "spend_per_order",
    "tenure_months", "loyalty_points", "satisfaction", "discount_sensitivity",
]

SEGMENT_COL = "segment"
LABEL_COL = "segment_label"


def _prepare_features(df: pd.DataFrame, features: List[str]) -> pd.DataFrame:
    """Select numeric features, coerce to float, fill missing with the median."""
    X = df[features].copy()
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce")
    X = X.fillna(X.median())
    return X


def _scale(X: pd.DataFrame) -> np.ndarray:
    """Standardise features so no single variable dominates the distance."""
    return StandardScaler().fit_transform(X)


def _cluster(method: str, X_scaled: np.ndarray, n_clusters: int) -> np.ndarray:
    """Run the requested clustering algorithm and return cluster labels."""
    if method == "kmeans":
        model = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
        return model.fit_predict(X_scaled)
    if method == "hierarchical":
        model = AgglomerativeClustering(n_clusters=n_clusters)
        return model.fit_predict(X_scaled)
    if method == "dbscan":
        # DBSCAN does not take n_clusters; eps chosen for standardised data.
        model = DBSCAN(eps=1.5, min_samples=10)
        return model.fit_predict(X_scaled)
    raise ValueError(f"Unknown segmentation method: '{method}'. "
                     "Use 'kmeans', 'hierarchical' or 'dbscan'.")


def _auto_label(segment_stats: pd.DataFrame) -> Dict[int, str]:
    """Assign a business-meaningful name to each cluster from its behaviour.

    Rank-based: each label type is assigned to the cluster that best fits it,
    so labels stay distinct and meaningful even when the whole population is
    e.g. high-churn (absolute thresholds would label everything the same).

      - most churn-prone cluster            -> "Potential Churners"
      - highest income + spend cluster      -> "High-Spenders"
      - highest order-frequency cluster     -> "Frequent Buyers"
      - lowest income cluster               -> "Budget-Conscious"
      - remaining clusters                  -> "Standard Customers"
    """
    stats = segment_stats.copy()
    idx = [int(i) for i in stats.index]
    labels: Dict[int, str] = {c: "Standard Customers" for c in idx}

    # rank each cluster by how strongly it fits each label (higher = better fit)
    fit = {c: {} for c in idx}
    for c, row in stats.iterrows():
        c = int(c)
        fit[c]["churners"] = row["churn_rate"] - row["satisfaction"] / 10.0
        fit[c]["spenders"] = row["income"] / 1000.0 + row["spend_per_order"] / 100.0
        fit[c]["frequent"] = row["orders_per_month"]
        fit[c]["budget"] = -row["income"]

    assigned: set[int] = set()

    def _take(label: str, key: str) -> None:
        # pick the best-fitting not-yet-assigned cluster
        candidates = [c for c in idx if c not in assigned]
        if not candidates:
            return
        best = max(candidates, key=lambda c: fit[c][key])
        labels[best] = label
        assigned.add(best)

    _take("Potential Churners", "churners")
    _take("High-Spenders", "spenders")
    _take("Frequent Buyers", "frequent")
    _take("Budget-Conscious", "budget")
    return labels


def segment_population(
    df: pd.DataFrame,
    method: str = "kmeans",
    n_clusters: int = 5,
    features: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Segment the population and attach cluster id + business label.

    Args:
        df: synthetic population DataFrame.
        method: "kmeans" | "hierarchical" | "dbscan".
        n_clusters: number of clusters (used by kmeans/hierarchical).
        features: columns to cluster on (defaults to SEGMENT_FEATURES).

    Returns:
        A copy of df with `segment` (cluster id) and `segment_label` columns.
        DBSCAN noise points get segment = -1 and label "Noise/Outliers".
    """
    features = features or SEGMENT_FEATURES
    out = df.copy()

    X = _prepare_features(out, features)
    X_scaled = _scale(X)
    labels = _cluster(method, X_scaled, n_clusters)

    out[SEGMENT_COL] = labels

    # Auto-label only the real clusters (exclude DBSCAN noise = -1).
    real_clusters = [c for c in out[SEGMENT_COL].unique() if c != -1]
    if real_clusters:
        stats = segment_summary(out, features=features)
        label_map = _auto_label(stats.loc[real_clusters])
    else:
        label_map = {}

    out[LABEL_COL] = out[SEGMENT_COL].map(label_map).fillna("Noise/Outliers")
    return out


def segment_summary(df: pd.DataFrame, features: Optional[List[str]] = None) -> pd.DataFrame:
    """Per-segment statistics: size, average behaviour, and churn rate."""
    features = features or SEGMENT_FEATURES
    data = df.copy()
    # numeric-looking strings (e.g. '1.0') must be coerced before aggregation
    for col in list(features) + ["churned"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    stats = (
        data.groupby(SEGMENT_COL)
        .agg(
            customers=("customer_id", "count"),
            income=("income", "mean"),
            orders_per_month=("orders_per_month", "mean"),
            spend_per_order=("spend_per_order", "mean"),
            tenure_months=("tenure_months", "mean"),
            loyalty_points=("loyalty_points", "mean"),
            satisfaction=("satisfaction", "mean"),
            churn_rate=("churned", "mean"),
        )
        .round(3)
    )
    return stats
