# DATA DOPPELGANGER

**Data Intelligence Engine — Synthetic Population Generator & Business Simulation Platform**

Data Doppelganger is a complete, end-to-end platform that lets companies test
products, pricing, and business strategies against a **synthetic population**
— artificial people that mimic the real population's statistics, relationships,
and behaviour. No real customer data is ever used.

The platform is built in **four stages**, each with its own folder in this
repository.

---

## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [The Four Stages](#the-four-stages)
  - [Stage 1 — Data Intelligence Engine](#stage-1--data-intelligence-engine)
  - [Stage 2 — Synthetic Population Engine](#stage-2--synthetic-population-engine)
  - [Stage 3 — Evaluation & Trust Engine](#stage-3--evaluation--trust-engine)
  - [Stage 4 — Business Simulation](#stage-4--business-simulation)
- [How the Stages Work Together](#how-the-stages-work-together)
- [Running the Tests](#running-the-tests)
- [Dataset](#dataset)
- [License](#license)

---

## Overview

Data Doppelganger answers a practical question: *"Before we launch a product,
a price change, or a marketing campaign, can we see how it would perform —
without touching real customers?"*

The answer is a pipeline of four stages:

1. **Stage 1** studies a real dataset and understands it (columns, statistics,
   distributions, relationships between fields).
2. **Stage 2** generates a large **synthetic population** that faithfully
   reproduces the real data's patterns — so companies can experiment on it.
3. **Stage 3** evaluates how trustworthy the synthetic data is (fidelity,
   privacy, fairness, ML utility) and produces a **trust score**.
4. **Stage 4** lets businesses run **business simulations** on the synthetic
   population — segmentation, pricing, churn, retention, and what-if scenarios.

All stages are decoupled: each can be run and tested independently.

---

## Project Structure

```
DATAdopelganger/
├── requirements/
│   └── requirements.txt           # One complete dependency file for all stages
├── stage-1/                       # Data Intelligence Engine
│   ├── engine/                    #   Ingestion, classification, quality, statistics,
│   │                              #   distributions, relationships, insights
│   ├── data/raw/
│   │   └── students.csv           #   Sample input dataset
│   └── main.py                    #   Entry point: runs all Stage 1 modules
├── stage-2/                       # Synthetic Population Engine
│   ├── population/                #   Learner, dependencies, generator,
│   │                              #   conditional generation, exporter
│   ├── scripts/                   #   generate_sample_data, run_module1, run_pipeline
│   ├── tests/                     #   Test suite (41 tests)
│   ├── data/                      #   Sample data, profile, dependencies, outputs
│   └── conftest.py
├── stage-3/                       # Evaluation & Trust Engine
│   ├── evaluation/                #   Statistical fidelity, distribution comparison,
│   │                              #   correlation analysis, ML utility, privacy risk,
│   │                              #   fairness, trust score, trust report
│   └── test_stage3.py             #   Demo / test script
└── stage-4/                       # Business Simulation
    ├── business/                  #   Segmentation, pricing, churn & retention,
    │                              #   what-if scenarios, BI dashboard
    ├── scripts/
    │   └── run_stage4.py          #   End-to-end demo
    ├── tests/                     #   Test suite (27 tests)
    └── data/                      #   Sample outputs
```

---

## System Requirements

- **Python 3.10+** (tested with Python 3.13)
- Operating system: Windows, macOS, or Linux
- No GPU required — all processing runs on CPU

---

## Installation

1. **Download / clone** this repository.

2. **Create a virtual environment** (recommended):

   ```bash
   # Windows (PowerShell)
   py -m venv venv
   .\venv\Scripts\Activate.ps1

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install all dependencies** (one command for all stages):

   ```bash
   pip install -r requirements/requirements.txt
   ```

   > **Tip (Windows):** if `pip` installs to a different environment than
   > `python`, use `python -m pip install -r requirements/requirements.txt`
   > so the packages land in the same interpreter you run.

---

## The Four Stages

### Stage 1 — Data Intelligence Engine

**Folder:** `stage-1/` · **Entry point:** `python main.py`

Stage 1 is the *understanding* layer. It ingests a real CSV and learns
everything there is to know about it:

| Module | File | What it does |
|--------|------|--------------|
| Ingestion | `engine/ingestion.py` | Loads CSV into memory, reports shape, columns, dtypes |
| Column Classification | `engine/classification.py` | Identifies identifier, numeric, categorical, boolean columns |
| Data Quality | `engine/quality.py` | Missing values, duplicates, outliers, data types |
| Statistics | `engine/statistics.py` | Mean, median, std, min/max, quartiles per numeric column |
| Distributions | `engine/distributions.py` | Distribution types and parameters for each column |
| Relationships | `engine/relationships.py` | Correlations and dependencies between columns |
| Insights | `engine/insights.py` | Human-readable summary of the dataset |

**Run it:**

```bash
cd stage-1
python main.py
```

---

### Stage 2 — Synthetic Population Engine

**Folder:** `stage-2/`

Stage 2 is the *generation* layer. Using what Stage 1 learned, it produces
**artificial records** that reproduce the real population's statistics and
dependencies:

| Module | File | What it does |
|--------|------|--------------|
| Schema & Classification | `population/schema.py`, `column_classifier.py` | Column types and generation rules |
| Statistical Learning | `population/learner.py` | Learns distributions + parameters for every column |
| Dependency Learning | `population/dependencies.py` | Learns relationships between columns (Gaussian Copula approach) |
| Synthetic Generation | `population/generator.py` | Generates artificial records using learned patterns |
| Conditional Generation | `population/conditional.py` | Generates specific populations (e.g. "age 20–30 AND city = Delhi") |
| Export | `population/exporter.py` | Exports generated records as CSV or Parquet |

**Run it:**

```bash
cd stage-2

# Generate the synthetic population (uses the sample data in data/)
python scripts/run_pipeline.py

# Or just re-generate the sample dataset
python scripts/generate_sample_data.py
```

The pipeline learns the real dataset (`data/sample_customers.csv`), builds the
dependency network, generates a synthetic population, and saves it to
`data/synthetic_population.csv` (and `.parquet`).

---

### Stage 3 — Evaluation & Trust Engine

**Folder:** `stage-3/` · **Demo:** `python test_stage3.py`

Stage 3 answers the critical question: *"Can we trust the synthetic data?"*
It compares the synthetic dataset against the real one across multiple
dimensions and produces a **trust score**:

| Module | File | What it does |
|--------|------|--------------|
| Statistical Fidelity | `evaluation/statistical_fidelity.py` | Mean/median/std/min/max comparison per column |
| Distribution Comparison | `evaluation/distribution_comparison.py` | KS statistic (numeric) / TVD (categorical) similarity |
| Correlation Analysis | `evaluation/correlation_analysis.py` | Pearson correlation similarity between column pairs |
| ML Utility | `evaluation/ml_utility.py` | Trains models on real vs. synthetic data; compares accuracy |
| Privacy Risk | `evaluation/privacy_risk.py` | Nearest-neighbor distance + exact duplicate detection |
| Fairness | `evaluation/fairness.py` | Representation and outcome-rate comparison across groups |
| Trust Score | `evaluation/trust_score.py` | Weighted overall trust score from the components |
| Trust Report | `evaluation/trust_report.py` | Writes a full human-readable report to a text file |

**Run it:**

```bash
cd stage-3
python test_stage3.py
```

This generates a sample real + synthetic dataset, runs all 8 evaluation
modules, and saves `trust_report.txt`.

---

### Stage 4 — Business Simulation

**Folder:** `stage-4/` · **Demo:** `python scripts/run_stage4.py`

Stage 4 is the *business testing* layer. It runs simulations against the
synthetic population from Stage 2, so companies can test strategies without
touching real customers:

| Module | File | What it does |
|--------|------|--------------|
| Customer Segmentation | `business/segmentation.py` | K-Means / hierarchical / DBSCAN clustering + auto business labels |
| Price & Promotion | `business/pricing.py` | Price changes, targeted discounts, loyalty rewards, subscriptions |
| Churn & Retention | `business/churn.py` | Churn prediction (logistic / RF / GBM) + retention strategies |
| What-if Scenarios | `business/scenarios.py` | Monte Carlo scenario modelling with uncertainty ranges |
| BI Dashboard | `business/dashboard.py` | One structured report: revenue, churn, retention, scenarios |

**Run it:**

```bash
cd stage-4
python scripts/run_stage4.py
```

The demo generates the synthetic population (via Stage 2), runs all 5 modules,
and prints the business intelligence dashboard. It also saves a JSON report to
`data/dashboard_report.json`.

**Important:** the Stage 4 demo expects the Stage 2 project to be available at
`../stage-2` (i.e. the folders must be siblings). This is the case in the
unified repository structure.

---

## How the Stages Work Together

```
Real CSV
   │
   ▼
┌──────────────────┐
│  Stage 1         │  Learns everything about the data
│  Data Intelligence │  (columns, stats, distributions, relationships)
└────────┬─────────┘
         │ learns patterns
         ▼
┌──────────────────┐
│  Stage 2         │  Generates a synthetic population
│  Synthetic Popula-│  (artificial people that mimic the real ones)
│  tion Engine     │
└────────┬─────────┘
         │ synthetic data
         ▼
┌──────────────────┐
│  Stage 3         │  Evaluates trustworthiness
│  Evaluation /    │  (fidelity, privacy, fairness, ML utility)
│  Trust Engine    │  → produces a trust score
└────────┬─────────┘
         │ trusted synthetic population
         ▼
┌──────────────────┐
│  Stage 4         │  Business simulations
│  Business        │  (segmentation, pricing, churn, scenarios)
│  Simulation      │  → business intelligence dashboard
└──────────────────┘
```

- **Stages 1 → 2** are the *generation pipeline*.
- **Stage 3** is the *quality gate* — it tells you whether the synthetic data
  is trustworthy enough to use.
- **Stage 4** is the *consumer* — it uses the trusted synthetic population to
  run business experiments.

---

## Running the Tests

Each stage has its own test suite. Run them from inside each stage's folder:

```bash
# Stage 2 — 41 tests
cd stage-2
python -m pytest tests/ -v

# Stage 4 — 27 tests
cd stage-4
python -m pytest tests/ -v

# Stage 3 — runs the evaluation demo
cd stage-3
python test_stage3.py
```

Stage 1 has no formal test suite; run `python main.py` in the `stage-1/`
folder to verify it works end-to-end.

---

## Dataset

The sample dataset used by the project is:

- **Stage 1:** `stage-1/data/raw/students.csv` — student records
- **Stage 2:** `stage-2/data/sample_customers.csv` — 20,000 synthetic customer
  records with 21 columns (demographics, behaviour, and churn labels),
  including a rich dependency network and a rare subgroup.

The Stage 2 `data/` folder also contains generated artifacts:
`dataset_profile.json`, `dependencies.json`, `synthetic_population.csv` /
`.parquet`, and `subgroup_delhi_20_30.csv`.

All data is either sample data or synthetic — **no real customer data** is
used anywhere in this project.

---

## License

This project is provided as-is for educational and development purposes.
