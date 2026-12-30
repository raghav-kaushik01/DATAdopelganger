"""
Module 5 — Business Intelligence Dashboard

Converts simulation results into understandable insights for decision-makers.

Displays:
  - Estimated revenue
  - Predicted churn
  - Customer retention
  - Segment-wise behaviour
  - Scenario comparisons
  - Uncertainty ranges (from Monte Carlo)

The dashboard is a structured report (dict) that can be rendered as readable
text or saved as JSON.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

import pandas as pd


def generate_dashboard(
    segmentation_summary: pd.DataFrame,
    pricing_results: dict,
    churn_results: dict,
    scenario_comparison: pd.DataFrame,
    retention_results: Optional[dict] = None,
) -> dict:
    """Assemble all Stage 4 outputs into a single structured report.

    Args:
        segmentation_summary: per-segment stats from Module 1.
        pricing_results: key pricing/promotion results from Module 2.
        churn_results: churn model metrics + high-risk summary from Module 3.
        scenario_comparison: scenario comparison table from Module 4.
        retention_results: retention simulation result from Module 3.

    Returns:
        A dict with sections: overview, segments, revenue, churn, retention,
        scenarios.
    """
    # --- segment-wise behaviour ---
    segments = []
    for seg_id, row in segmentation_summary.iterrows():
        segments.append({
            "segment_id": int(seg_id),
            "customers": int(row["customers"]),
            "avg_income": round(float(row["income"]), 2),
            "avg_orders": round(float(row["orders_per_month"]), 2),
            "avg_spend": round(float(row["spend_per_order"]), 2),
            "avg_satisfaction": round(float(row["satisfaction"]), 2),
            "churn_rate": round(float(row["churn_rate"]), 4),
        })

    # --- headline numbers ---
    baseline = scenario_comparison[scenario_comparison["scenario"] == "baseline"]
    baseline_revenue = float(baseline["revenue_mean"].iloc[0]) if len(baseline) else 0.0
    baseline_churn = float(baseline["churn_rate_mean"].iloc[0]) if len(baseline) else 0.0

    report = {
        "overview": {
            "estimated_revenue": round(baseline_revenue, 2),
            "predicted_churn_rate": round(baseline_churn, 4),
            "predicted_retention_rate": round(1 - baseline_churn, 4),
            "n_segments": len(segments),
            "total_customers": int(segmentation_summary["customers"].sum()),
        },
        "segments": segments,
        "revenue": {
            "baseline_revenue": pricing_results.get("revenue_baseline", baseline_revenue),
            "price_change_impact": round(pricing_results.get("price_change_pct", 0) * 100, 1),
            "revenue_change_pct": pricing_results.get("revenue_change_pct"),
            "discount_impact_pct": pricing_results.get("discount_change_pct"),
            "subscription": pricing_results.get("subscription"),
        },
        "churn": {
            "model_metrics": churn_results.get("model_metrics", {}),
            "high_risk_customers": churn_results.get("n_high_risk"),
            "high_risk_fraction": churn_results.get("high_risk_fraction"),
            "avg_churn_risk": churn_results.get("avg_risk"),
            "high_risk_by_segment": churn_results.get("by_segment", {}),
        },
        "retention": retention_results,
        "scenarios": scenario_comparison.to_dict(orient="records"),
        "uncertainty_note": (
            "Revenue and churn figures include 95% confidence intervals from "
            "Monte Carlo simulation (200 runs per scenario)."
        ),
    }
    return report


def render_dashboard(report: dict) -> str:
    """Render the dashboard report as human-readable text."""
    lines: list[str] = []
    ov = report["overview"]
    lines.append("=" * 60)
    lines.append("BUSINESS INTELLIGENCE DASHBOARD")
    lines.append("=" * 60)
    lines.append("\n[ OVERVIEW ]")
    lines.append(f"  Estimated revenue      : {ov['estimated_revenue']:,.2f}")
    lines.append(f"  Predicted churn rate   : {ov['predicted_churn_rate']:.2%}")
    lines.append(f"  Predicted retention    : {ov['predicted_retention_rate']:.2%}")
    lines.append(f"  Customer segments      : {ov['n_segments']}")
    lines.append(f"  Total customers        : {ov['total_customers']:,}")

    lines.append("\n[ CUSTOMER SEGMENTS ]")
    for seg in report["segments"]:
        lines.append(
            f"  Segment {seg['segment_id']}: {seg['customers']:>6,} customers | "
            f"income {seg['avg_income']:>10,.0f} | orders {seg['avg_orders']:.1f} | "
            f"spend {seg['avg_spend']:>8,.0f} | churn {seg['churn_rate']:.1%}"
        )

    rev = report["revenue"]
    lines.append("\n[ REVENUE ]")
    lines.append(f"  Baseline revenue           : {rev['baseline_revenue']:,.2f}")
    if rev.get("revenue_change_pct") is not None:
        lines.append(f"  Price change impact        : {rev['price_change_impact']}% -> "
                     f"revenue {rev['revenue_change_pct']:+.2f}%")
    if rev.get("discount_impact_pct") is not None:
        lines.append(f"  Discount impact on revenue : {rev['discount_impact_pct']:+.2f}%")

    churn = report["churn"]
    lines.append("\n[ CHURN ]")
    for name, metrics in churn.get("model_metrics", {}).items():
        lines.append(f"  {name:<18s} accuracy {metrics['accuracy']:.3f} | "
                     f"roc_auc {metrics['roc_auc']:.3f}")
    lines.append(f"  High-risk customers       : {churn.get('high_risk_customers')} "
                 f"({churn.get('high_risk_fraction', 0):.1%})")

    if report.get("retention"):
        ret = report["retention"]
        lines.append("\n[ RETENTION ]")
        lines.append(f"  Strategy        : {ret['strategy']} (target: {ret['target_segment']})")
        lines.append(f"  Churn rate      : {ret['expected_churn_rate_baseline']:.2%} -> "
                     f"{ret['expected_churn_rate_new']:.2%}")
        lines.append(f"  Customers saved : ~{ret['customers_saved_estimate']}")

    lines.append("\n[ SCENARIO COMPARISON ]")
    for s in report["scenarios"]:
        lines.append(
            f"  {s['scenario']:<12s} revenue {s['revenue_mean']:>12,.0f} "
            f"(95% CI {s['revenue_ci95']}) | churn {s['churn_rate_mean']:.2%}"
        )
    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def save_dashboard(report: dict, path: str) -> str:
    """Save the dashboard report as JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    return str(path)
