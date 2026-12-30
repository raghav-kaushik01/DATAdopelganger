"""
End-to-end Stage 4 demo: run all five modules on the synthetic population
produced by Stage 2, then print the business intelligence dashboard.

Pipeline:
    Stage 2 synthetic population
      -> Module 1: segment customers
      -> Module 2: price & promotion simulation
      -> Module 3: churn & retention simulation
      -> Module 4: what-if scenarios (Monte Carlo)
      -> Module 5: business intelligence dashboard

Run:  python scripts/run_stage4.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Allow importing both stage-2 (population generation) and stage-4 (business).
STAGE2 = Path(__file__).resolve().parent.parent.parent / "stage-2-synthetic-population"
STAGE4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STAGE2))
sys.path.insert(0, str(STAGE4))

from population.learner import learn_dataset          # Stage 2
from population.dependencies import learn_dependencies  # Stage 2
from population.generator import SyntheticGenerator    # Stage 2

from business.segmentation import segment_population, segment_summary   # Module 1
from business.pricing import (                                       # Module 2
    simulate_price_change, simulate_discount,
    simulate_loyalty_rewards, simulate_subscription,
)
from business.churn import (                                          # Module 3
    train_churn_models, predict_churn_risk, identify_high_risk,
    simulate_retention, survival_by_tenure,
)
from business.scenarios import compare_scenarios                     # Module 4
from business.dashboard import generate_dashboard, render_dashboard, save_dashboard  # Module 5

DATA_DIR = STAGE2 / "data"


def build_synthetic_population(n: int = 5000) -> pd.DataFrame:
    """Generate the synthetic population using Stage 2 (the real pipeline)."""
    real = pd.read_csv(DATA_DIR / "sample_customers.csv")
    profile = learn_dataset(real, dataset_name="sample_customers")
    deps = learn_dependencies(real, profile)
    gen = SyntheticGenerator(profile, deps, seed=7)
    return gen.generate(n)


def main() -> None:
    print("Generating synthetic population (Stage 2)...")
    pop = build_synthetic_population(5000)
    print(f"Synthetic population: {pop.shape[0]} customers x {pop.shape[1]} columns\n")

    # ---------------- Module 1: Segmentation ----------------
    print("[Module 1] Customer Segmentation Engine")
    segmented = segment_population(pop, method="kmeans", n_clusters=5)
    seg_summary = segment_summary(segmented)
    print(seg_summary[["customers", "income", "orders_per_month",
                      "spend_per_order", "satisfaction", "churn_rate"]].to_string())
    print(f"  -> Segment labels: {sorted(segmented['segment_label'].unique())}\n")

    # ---------------- Module 2: Price & Promotion ----------------
    print("[Module 2] Price & Promotion Simulator")
    price_result = simulate_price_change(segmented, pct_change=0.10, segment_col="segment_label")
    print(f"  Price +10%: revenue {price_result['revenue_change_pct']:+.2f}%, "
          f"orders {price_result['orders_change_pct']:+.2f}%")

    discount_result = simulate_discount(segmented, "Potential Churners", discount_pct=0.15)
    print(f"  15% discount to 'Potential Churners': revenue {discount_result['revenue_change_pct']:+.2f}%, "
          f"orders {discount_result['orders_change_pct']:+.2f}%")

    loyalty_result = simulate_loyalty_rewards(segmented, reward_strength=0.15)
    print(f"  Loyalty rewards: churn {loyalty_result['churn_rate_baseline']:.2%} -> "
          f"{loyalty_result['churn_rate_new']:.2%}")

    subscription_result = simulate_subscription(segmented, monthly_price=199.0)
    print(f"  Subscription @199/mo: 12m revenue {subscription_result['subscription_12m_revenue']:,.0f} "
          f"(vs one-off {subscription_result['one_off_monthly_revenue']:,.0f}/mo)\n")

    # ---------------- Module 3: Churn & Retention ----------------
    print("[Module 3] Churn & Retention Simulator")
    trained = train_churn_models(segmented)
    for name, spec in trained.items():
        m = spec["metrics"]
        print(f"  {name:<18s} accuracy {m['accuracy']:.3f} | roc_auc {m['roc_auc']:.3f}")

    at_risk = predict_churn_risk(segmented, trained, model_name="gradient_boosting")
    high_risk = identify_high_risk(at_risk, threshold=0.6)
    print(f"  High-risk customers (>=0.6): {high_risk['n_high_risk']} "
          f"({high_risk['high_risk_fraction']:.1%})")

    retention = simulate_retention(at_risk, "discount", effectiveness=0.20,
                                   target_segment="Potential Churners")
    print(f"  Retention (20% discount to Potential Churners): ~{retention['customers_saved_estimate']} saved\n")

    survival = survival_by_tenure(segmented)
    print("  Survival by tenure (first/last bucket):")
    print(f"    tenure {survival.index[0]}: survival {survival['survival_probability'].iloc[0]:.2%}")
    print(f"    tenure {survival.index[-1]}: survival {survival['survival_probability'].iloc[-1]:.2%}\n")

    # ---------------- Module 4: What-if Scenarios ----------------
    print("[Module 4] What-if Scenario Engine (Monte Carlo, 200 runs each)")
    scenarios = [
        {"name": "price_up_10", "params": {"price_change_pct": 10}},
        {"name": "income_up_10", "params": {"income_change_pct": 10}},
        {"name": "marketing_x2", "params": {"marketing_multiplier": 2.0}},
        {"name": "retention_campaign", "params": {"retention_campaign": 0.20}},
    ]
    comparison = compare_scenarios(at_risk, [s["params"] for s in scenarios], n_simulations=200)
    print(comparison.to_string(index=False))
    print()

    # ---------------- Module 5: Dashboard ----------------
    print("[Module 5] Business Intelligence Dashboard")
    churn_metrics = {name: spec["metrics"] for name, spec in trained.items()}
    churn_results = {
        "model_metrics": churn_metrics,
        "n_high_risk": high_risk["n_high_risk"],
        "high_risk_fraction": high_risk["high_risk_fraction"],
        "avg_risk": high_risk["avg_risk"],
        "by_segment": high_risk["by_segment"],
    }
    pricing_results = {
        "revenue_baseline": price_result["revenue_baseline"],
        "price_change_pct": price_result["price_change_pct"],
        "revenue_change_pct": price_result["revenue_change_pct"],
        "discount_change_pct": discount_result["revenue_change_pct"],
        "subscription": subscription_result,
    }
    dashboard = generate_dashboard(
        seg_summary, pricing_results, churn_results, comparison, retention_results=retention
    )
    print(render_dashboard(dashboard))

    out = STAGE4 / "data" / "dashboard_report.json"
    save_dashboard(dashboard, str(out))
    print(f"\nDashboard report saved -> {out}")


if __name__ == "__main__":
    main()
