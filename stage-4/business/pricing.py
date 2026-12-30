"""
Module 2 — Price & Promotion Simulator

Experiments with pricing and promotional strategies on the synthetic
population and estimates their effect on customer behaviour and revenue.

Strategies:
  - Price increase        : raise prices by x% and model the demand response
  - Targeted discounts    : give a discount to a specific segment
  - Loyalty rewards        : reward loyal customers (retention uplift)
  - Subscription pricing  : compare a subscription model vs one-off purchases

Technique: price-response modelling. Each customer gets a price elasticity
(how strongly their order volume reacts to a price change). Elasticity is
modeled per customer: more discount-sensitive and lower-income customers are
more elastic (more sensitive to price changes).

Revenue = order volume * spend per order.
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd

# Base price elasticity: a 1% price rise reduces order volume by ~1.2% on
# average (typical for consumer goods). Adjusted per customer below.
BASE_ELASTICITY = -1.2


def _numeric(series: pd.Series) -> pd.Series:
    """Coerce a series to numeric, handling numeric-looking strings."""
    return pd.to_numeric(series, errors="coerce")


def _normalise(series: pd.Series) -> np.ndarray:
    """Scale a series to [0, 1] for building per-customer adjustments."""
    series = _numeric(series)
    lo, hi = series.min(), series.max()
    if hi == lo or pd.isna(lo) or pd.isna(hi):
        return np.zeros(len(series))
    return ((series - lo) / (hi - lo)).fillna(0.0).to_numpy()


def customer_elasticity(df: pd.DataFrame, base: float = BASE_ELASTICITY) -> np.ndarray:
    """Per-customer price elasticity.

    More discount-sensitive customers and lower-income customers react more
    strongly to price changes (more elastic).
    """
    discount_norm = _normalise(df["discount_sensitivity"])
    income_norm = _normalise(df["income"])
    return base * (1.0 + 0.5 * discount_norm - 0.3 * income_norm)


def _revenue(df: pd.DataFrame) -> float:
    """Total revenue = order volume * spend per order."""
    orders = _numeric(df["orders_per_month"])
    spend = _numeric(df["spend_per_order"])
    return float((orders * spend).sum())


def simulate_price_change(
    df: pd.DataFrame, pct_change: float, segment_col: Optional[str] = None
) -> Dict[str, float]:
    """Simulate a uniform price change (e.g. 0.10 = +10%).

    Order volume responds via each customer's elasticity; spend per order
    scales directly with the price change.

    Returns a result dict with baseline and new revenue, order volume, and
    the change. If segment_col is given, also a per-segment breakdown.
    """
    elasticity = customer_elasticity(df)
    orders_new = df["orders_per_month"] * (1.0 + elasticity * pct_change)
    orders_new = orders_new.clip(lower=0)
    spend_new = df["spend_per_order"] * (1.0 + pct_change)

    revenue_base = _revenue(df)
    revenue_new = float((orders_new * spend_new).sum())

    result = {
        "price_change_pct": pct_change,
        "revenue_baseline": round(revenue_base, 2),
        "revenue_new": round(revenue_new, 2),
        "revenue_change_pct": round((revenue_new - revenue_base) / revenue_base * 100, 2),
        "orders_baseline": round(float(df["orders_per_month"].sum()), 1),
        "orders_new": round(float(orders_new.sum()), 1),
        "orders_change_pct": round(
            (orders_new.sum() - df["orders_per_month"].sum())
            / df["orders_per_month"].sum() * 100, 2
        ),
    }

    if segment_col and segment_col in df.columns:
        seg = pd.DataFrame({
            "segment": df[segment_col],
            "rev_base": df["orders_per_month"] * df["spend_per_order"],
            "rev_new": orders_new * spend_new,
        })
        pivot = seg.groupby("segment")[["rev_base", "rev_new"]].sum()
        pivot["change_pct"] = (pivot["rev_new"] - pivot["rev_base"]) / pivot["rev_base"] * 100
        result["by_segment"] = {
            str(k): {
                "revenue_baseline": round(v["rev_base"], 2),
                "revenue_new": round(v["rev_new"], 2),
                "change_pct": round(v["change_pct"], 2),
            }
            for k, v in pivot.iterrows()
        }
    return result


def simulate_discount(
    df: pd.DataFrame,
    target_segment: str,
    discount_pct: float,
    segment_col: str = "segment_label",
) -> Dict[str, float]:
    """Give a discount to a specific segment and measure the response.

    A discount is a negative price change, so order volume increases for the
    targeted segment (by their elasticity), while spend per order drops.
    """
    mask = df[segment_col] == target_segment
    if mask.sum() == 0:
        raise ValueError(f"No customers in segment '{target_segment}'")

    elasticity = customer_elasticity(df)
    price_change = -discount_pct  # discount = price reduction

    orders_new = _numeric(df["orders_per_month"]).astype(float)
    spend_new = _numeric(df["spend_per_order"]).astype(float)
    orders_new[mask] = orders_new[mask] * (1.0 + elasticity[mask] * price_change)
    orders_new[mask] = orders_new[mask].clip(lower=0)
    spend_new[mask] = spend_new[mask] * (1.0 + price_change)

    revenue_base = _revenue(df)
    revenue_new = float((orders_new * spend_new).sum())

    return {
        "target_segment": target_segment,
        "discount_pct": discount_pct,
        "customers_targeted": int(mask.sum()),
        "revenue_baseline": round(revenue_base, 2),
        "revenue_new": round(revenue_new, 2),
        "revenue_change_pct": round((revenue_new - revenue_base) / revenue_base * 100, 2),
        "orders_change_pct": round(
            (orders_new.sum() - df["orders_per_month"].sum())
            / df["orders_per_month"].sum() * 100, 2
        ),
    }


def simulate_loyalty_rewards(
    df: pd.DataFrame, reward_strength: float = 0.15, target_segment: Optional[str] = None
) -> Dict[str, float]:
    """Simulate loyalty rewards: they reduce churn and lift satisfaction.

    reward_strength is the fraction of churn probability removed for the
    rewarded customers (0.15 = 15% relative churn reduction).
    """
    mask = pd.Series(True, index=df.index)
    if target_segment is not None:
        mask = df["segment_label"] == target_segment

    # baseline churn rate
    churn_base = float(df["churned"].mean())
    # rewarded customers: churn probability scaled down
    churn_new = df["churned"].copy()
    # deterministic-ish reduction: keep the same customers but fewer churn
    reduction = reward_strength
    # flip some churned -> not churned for rewarded customers
    churned_idx = df.index[df["churned"] & mask]
    n_flip = int(len(churned_idx) * reduction)
    if n_flip > 0:
        flip = np.random.default_rng(42).choice(churned_idx, size=n_flip, replace=False)
        churn_new.loc[flip] = False

    churn_new_rate = float(churn_new.mean())
    return {
        "strategy": "loyalty_rewards",
        "reward_strength": reward_strength,
        "customers_rewarded": int(mask.sum()),
        "churn_rate_baseline": round(churn_base, 4),
        "churn_rate_new": round(churn_new_rate, 4),
        "churn_reduction_pct": round((churn_base - churn_new_rate) / churn_base * 100, 2),
    }


def simulate_subscription(
    df: pd.DataFrame, monthly_price: float, churn_monthly: float = 0.05
) -> Dict[str, float]:
    """Compare a subscription model against the current one-off purchase model.

    Subscription revenue = subscribers * monthly_price, with monthly churn.
    One-off revenue is the current monthly revenue (orders * spend).
    """
    subscribers = len(df)
    one_off_monthly = _revenue(df)

    # simple subscription model over 12 months with monthly churn
    months = 12
    remaining = subscribers
    total = 0.0
    for _ in range(months):
        total += remaining * monthly_price
        remaining *= (1 - churn_monthly)

    return {
        "monthly_price": monthly_price,
        "subscribers": subscribers,
        "one_off_monthly_revenue": round(one_off_monthly, 2),
        "subscription_12m_revenue": round(total, 2),
        "subscription_monthly_equivalent": round(total / months, 2),
    }
