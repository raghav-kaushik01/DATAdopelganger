"""
Stage 4 — Business Simulation

Modules:
  1. Customer Segmentation Engine  (segmentation) - group customers into types
  2. Price & Promotion Simulator   (pricing)     - test pricing strategies
  3. Churn & Retention Simulator   (churn)       - predict & reduce churn
  4. What-if Scenario Engine       (scenarios)   - Monte Carlo scenario modelling
  5. Business Intelligence Dashboard (dashboard) - turn results into insights
"""

from .segmentation import segment_population, segment_summary, SEGMENT_FEATURES
from .pricing import (
    simulate_price_change,
    simulate_discount,
    simulate_loyalty_rewards,
    simulate_subscription,
    customer_elasticity,
)
from .churn import (
    train_churn_models,
    predict_churn_risk,
    identify_high_risk,
    simulate_retention,
    survival_by_tenure,
)
from .scenarios import run_scenario, compare_scenarios
from .dashboard import generate_dashboard, render_dashboard, save_dashboard

__all__ = [
    "segment_population",
    "segment_summary",
    "SEGMENT_FEATURES",
    "simulate_price_change",
    "simulate_discount",
    "simulate_loyalty_rewards",
    "simulate_subscription",
    "customer_elasticity",
    "train_churn_models",
    "predict_churn_risk",
    "identify_high_risk",
    "simulate_retention",
    "survival_by_tenure",
    "run_scenario",
    "compare_scenarios",
    "generate_dashboard",
    "render_dashboard",
    "save_dashboard",
]
