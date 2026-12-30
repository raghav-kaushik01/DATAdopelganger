# Stage 4 — Business Simulation

The business-testing layer of the Data Doppelganger. Stage 2 produced a
synthetic population; Stage 4 lets companies **test products and strategies
against it** without touching real people.

## The 5 modules

| # | Module | File | What it does |
|---|--------|------|--------------|
| 1 | **Customer Segmentation Engine** | `business/segmentation.py` | Splits the population into meaningful customer groups (K-Means, hierarchical clustering, DBSCAN) with automatic business names. |
| 2 | **Price & Promotion Simulator** | `business/pricing.py` | Models what happens to orders and revenue when prices change, discounts are offered, loyalty rewards are added, or a subscription is launched. |
| 3 | **Churn & Retention Simulator** | `business/churn.py` | Predicts which customers will churn (logistic / random forest / gradient boosting + survival analysis) and simulates retention strategies. |
| 4 | **What-if Scenario Engine** | `business/scenarios.py` | Runs hypothetical worlds (income up, prices up, marketing doubled, retention campaign) with Monte Carlo simulation and returns uncertainty ranges. |
| 5 | **Business Intelligence Dashboard** | `business/dashboard.py` | Turns all module outputs into one report: estimated revenue, predicted churn, retention, segment behaviour, scenario comparisons, uncertainty ranges. |

## Setup

```bash
pip install -r requirements.txt
```

(Requires Python 3.10+, pandas, numpy, scipy, scikit-learn.)

## Run

### Demo (end-to-end pipeline)

```bash
python scripts/run_stage4.py
```

Generates the synthetic population with Stage 2, runs all 5 Stage 4
modules, and prints the dashboard. Saves a JSON report to
`data/dashboard_report.json`.

### Tests

```bash
python -m pytest tests/ -v
```

27 tests cover all five modules.

## Quick usage

```python
from business import (
    segment_population, segment_summary,   # Module 1
    simulate_price_change, simulate_discount,   # Module 2
    train_churn_models, predict_churn_risk,  # Module 3
    compare_scenarios,                      # Module 4
    generate_dashboard, render_dashboard,   # Module 5
)

population = segment_population(df, method="kmeans", n_clusters=5)
segment_summary(population)

price = simulate_price_change(population, pct_change=0.10)   # +10% prices
discount = simulate_discount(population, "High-Spenders", 0.15)

trained = train_churn_models(population)
at_risk = predict_churn_risk(population, trained)

comparison = compare_scenarios(at_risk, [{"price_change_pct": 10},
                                         {"retention_campaign": 0.2}])

dashboard = generate_dashboard(...)
print(render_dashboard(dashboard))
```

## Scenario parameters

Each scenario is a dict of optional keys:

- `price_change_pct` — price change in percent, e.g. `10` for +10%
- `income_change_pct` — customer income change in percent
- `marketing_multiplier` — multiplier on marketing spend (e.g. `2.0` = double)
- `retention_campaign` — fraction of churn removed (e.g. `0.20` = 20% reduction)

## Notes

- Stage 4 consumes the Stage 2 synthetic population (`data/synthetic_population.csv`).
- Monte Carlo runs (200 per scenario) produce 95% confidence intervals for
  revenue and churn, so decision-makers see uncertainty ranges, not just
  single numbers.
- All data is synthetic; no real customer data is used.
