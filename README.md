# DATA Doppelgänger

**A data-intelligence and synthetic-population toolkit for exploring customer data and generating statistically similar artificial populations.**

DATA Doppelgänger is organised into two development stages:

- **Stage 1 – Data Intelligence Engine:** inspects a CSV dataset and produces a console-based report covering column types, data quality, descriptive statistics, distributions, correlations, and rule-based insights.
- **Stage 2 – Synthetic Population Engine:** learns statistical patterns and selected relationships from a dataset, generates synthetic records, creates condition-based subgroups, and exports the results to CSV or Parquet.

The repository currently contains the two Python stages. The interactive marketing/product launch interface shown in separate demos is not part of the source tree documented here; this README describes only functionality verified in the repository.

---

## Contents

- [What the project does](#what-the-project-does)
- [Repository structure](#repository-structure)
- [Stage 1: Data Intelligence Engine](#stage-1-data-intelligence-engine)
- [Stage 2: Synthetic Population Engine](#stage-2-synthetic-population-engine)
- [How the Stage 2 pipeline works](#how-the-stage-2-pipeline-works)
- [Installation](#installation)
- [Run Stage 1](#run-stage-1)
- [Run Stage 2](#run-stage-2)
- [Run the tests](#run-the-tests)
- [Data and generated artifacts](#data-and-generated-artifacts)
- [Technical design notes and limitations](#technical-design-notes-and-limitations)
- [Contributing](#contributing)

---

## What the project does

The project explores two connected data workflows:

1. **Understand a dataset.** Load tabular data, identify column types, inspect missing values and duplicates, calculate descriptive statistics, detect potential outliers, examine numerical relationships, and generate basic textual insights.
2. **Learn and reproduce population patterns.** Learn per-column distributions and probabilities, identify selected dependencies between columns, generate artificial records from those learned patterns, request subgroups using conditions, and save the generated data.

The intention is to preserve useful statistical structure—not to copy rows from the source dataset. Generated identifiers are freshly created, and the generator samples values from learned summaries and distributions.

> **Important:** Synthetic records are model-generated data, not real customers or guaranteed replicas of real-world behaviour. Statistical similarity on selected metrics does not establish privacy protection, causal validity, or suitability for every downstream use. Validate generated data for the intended application.

## Repository structure

```text
DATAdopelganger/
├── stage-1/
│   ├── main.py
│   ├── requirements.txt
│   ├── README.md
│   ├── data/
│   │   └── raw/
│   │       └── students.csv
│   └── engine/
│       ├── __init__.py
│       ├── ingestion.py
│       ├── classification.py
│       ├── quality.py
│       ├── statistics.py
│       ├── distributions.py
│       ├── relationships.py
│       └── insights.py
│
└── stage-2/
    ├── requirements.txt
    ├── conftest.py
    ├── population/
    │   ├── __init__.py
    │   ├── schema.py
    │   ├── column_classifier.py
    │   ├── learner.py
    │   ├── dependencies.py
    │   ├── generator.py
    │   ├── conditional.py
    │   └── exporter.py
    ├── scripts/
    │   ├── generate_sample_data.py
    │   ├── run_module1.py
    │   └── run_pipeline.py
    ├── tests/
    │   ├── test_module1.py
    │   ├── test_dependencies.py
    │   ├── test_generator.py
    │   ├── test_conditional.py
    │   └── test_exporter.py
    └── data/
        ├── sample_customers.csv
        ├── dataset_profile.json
        ├── dependencies.json
        ├── synthetic_population.csv
        ├── synthetic_population.parquet
        └── subgroup_delhi_20_30.csv
```

The data files shown under `stage-2/data/` are sample inputs and generated artifacts. The pipeline can recreate the profile, dependency report, and synthetic exports.

---

## Stage 1: Data Intelligence Engine

**Entry point:** `stage-1/main.py`

Stage 1 runs a sequential analysis over `stage-1/data/raw/students.csv` and prints the results in the terminal.

| Component | Responsibility |
|---|---|
| `engine/ingestion.py` | Validates the input path and CSV file, then loads it into a Pandas DataFrame. |
| `engine/classification.py` | Classifies columns as identifier, datetime, numerical, categorical, text, or unknown using data types and column-name/value heuristics. |
| `engine/quality.py` | Reports missing-value counts and percentages, duplicate-row count, and dataset dimensions. |
| `engine/statistics.py` | Calculates mean, median, mode, standard deviation, variance, minimum, maximum, and quartiles for numerical columns. |
| `engine/distributions.py` | Calculates skewness, kurtosis, IQR-based outlier boundaries, and potential outlier counts for numerical columns; also reports categorical value counts. |
| `engine/relationships.py` | Calculates Pearson correlations between numerical columns and records pairs whose absolute correlation is at least 0.70. |
| `engine/insights.py` | Produces rule-based text observations from quality, statistics, distribution, and relationship reports. |

### Stage 1 output

The console report contains:

1. Dataset dimensions, column names, and a preview.
2. Column classifications.
3. Missing values, missing percentages, and duplicate count.
4. Numerical descriptive statistics.
5. Distribution summaries and potential outliers.
6. Numerical correlation matrix and strong relationships.
7. Automatically generated textual insights.

Stage 1 is currently a command-line analysis script. Although its requirements file includes Streamlit and visualisation packages, the checked-in `main.py` does not launch a Streamlit interface.

---

## Stage 2: Synthetic Population Engine

**Package:** `stage-2/population/`

Stage 2 is a modular Python package that learns a dataset profile and relationships, then generates synthetic records.

### Module 1 – Statistical Learning Engine

**Files:** `population/schema.py`, `population/column_classifier.py`, `population/learner.py`

Learns a profile for each column and stores it in a `DatasetProfile`.

Column types handled by the learner:

| Column type | What is learned |
|---|---|
| Numeric | Count, mean, standard deviation, range, quartiles, skewness, kurtosis, integer-valued flag, and a fitted distribution when enough data is available. |
| Categorical | Category frequencies, probabilities, mode, number of categories, and entropy. |
| Boolean | Probability of `True`. |
| Datetime | Minimum and maximum observed timestamps, represented as epoch seconds. |
| Identifier | Aggregate range information only; individual identifier values are not modelled as behavioural data. |

For numeric columns with at least 30 usable observations, the learner attempts to fit candidate distributions:

- Normal
- Lognormal
- Uniform
- Exponential
- Gamma
- Beta

It selects the candidate with the lowest Akaike Information Criterion (AIC) among successful fits. Extreme values are clipped to the 0.5th and 99.5th percentiles for fitting stability; descriptive statistics retain the observed data.

`ColumnProfile` and `DatasetProfile` are dataclasses. A dataset profile can be serialized to JSON using `save()` and read back as a dictionary using `load()`.

### Module 2 – Dependency Learning

**File:** `population/dependencies.py`

Learns selected relationships between columns:

- **Numeric ↔ numeric:** Gaussian-rank-transformed correlations, used by the Gaussian Copula generator.
- **Categorical ↔ categorical:** chi-square association, Cramér's V effect size, and conditional probabilities.
- **Categorical ↔ numeric:** one-way ANOVA and per-category numeric means and standard deviations.

The implementation keeps up to three significant categorical partners per column. The thresholds are defined in the module:

- Cramér's V threshold: `0.10`
- Chi-square p-value threshold: `0.05`
- ANOVA p-value threshold: `0.05`

These are implementation settings, not universal definitions of meaningful relationships. Association does not imply causation.

### Module 3 – Synthetic Generation Engine

**File:** `population/generator.py`

`SyntheticGenerator` combines the learned profile and dependency information.

The generator uses different strategies according to column type:

- Numeric columns without a categorical dependency are sampled jointly using a **Gaussian Copula** and transformed through the fitted marginal distributions.
- Numeric columns with a learned categorical dependency are sampled from a normal distribution using the mean and standard deviation learned for the sampled category.
- Categorical columns are sampled from learned marginal probabilities or blended conditional probabilities from already-generated partner columns.
- Boolean columns are sampled from their learned true probability, optionally conditioned on available partners.
- Datetimes are sampled within the observed minimum and maximum range.
- Identifiers are generated afresh, starting beyond the observed maximum when aggregate identifier information is available.

A random seed can be passed to `SyntheticGenerator` to make generation reproducible for the same setup and call sequence.

### Module 4 – Conditional Generation

**File:** `population/conditional.py`

`generate_conditional()` generates records that satisfy requested conditions using **rejection sampling**:

1. Generate a batch of candidate synthetic records.
2. Keep rows matching all supplied conditions.
3. Repeat until the requested count is reached or the attempt limit is exhausted.

Supported condition styles:

```python
conditions = {
    "city": "Delhi",                  # categorical
    "is_active": True,                # boolean
    "age": {"min": 20, "max": 30},    # numeric range
    "signup_date": {"min": "2023-01-01"}  # datetime range
}
```

The function validates column names and condition formats. It returns up to the requested count and issues a warning if it cannot find enough matching records within the configured attempts.

**Trade-off:** Rare combinations may require many candidate rows. The current implementation uses a default of 10 batches and a batch size of at least `max(count * 5, 500)`. Identifier columns are not filtered.

### Module 5 – Export Engine

**File:** `population/exporter.py`

- `export_dataset(df, path, fmt)` writes a DataFrame to CSV or Parquet.
- `generate_and_export(...)` generates a population (optionally with conditions) and writes it to disk.

Parquet export requires `pyarrow`. Unsupported formats raise a `ValueError`.

---

## How the Stage 2 pipeline works

The end-to-end demonstration is `stage-2/scripts/run_pipeline.py`.

```text
Sample customer dataset
          |
          v
Module 1: Statistical learning
          |
          +----> dataset_profile.json
          |
          v
Module 2: Dependency learning
          |
          +----> dependencies.json
          |
          v
Module 3: Synthetic generation
          |
          v
Fidelity checks (selected statistics and relationships)
          |
          v
Module 4: Conditional subgroup generation
          |
          v
Module 5: CSV / Parquet export
```

The demo script performs these operations:

1. Loads `data/sample_customers.csv`.
2. Learns and saves the dataset profile.
3. Learns and saves column dependencies.
4. Generates 5,000 synthetic records using seed `7`.
5. Prints selected real-versus-synthetic comparisons:
   - Numeric means.
   - Top two category proportions.
   - The `churned` versus `satisfaction` correlation, when those columns exist.
6. Generates 1,000 records for customers aged 20–30 in Delhi.
7. Exports a 5,000-row synthetic CSV, a 5,000-row Parquet file, and a 1,000-row Delhi subgroup CSV.

The fidelity report is a small diagnostic comparison, not a comprehensive statistical validation or formal privacy audit.

---

## Installation

### Requirements

- Python 3.10 or newer is recommended.
- `pip`
- A terminal (PowerShell, Command Prompt, macOS Terminal, or Linux shell)

Use a separate virtual environment for each stage because the stages have different dependency files.

### Clone the repository

```bash
git clone https://github.com/raghav-kaushik01/DATAdopelganger.git
cd DATAdopelganger
```

### Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## Run Stage 1

From the repository root:

```bash
cd stage-1
pip install -r requirements.txt
python main.py
```

Run the command from inside `stage-1`, because the script loads the relative path `data/raw/students.csv`.

The script prints the analysis report in the terminal. It does not currently expose command-line arguments for selecting another CSV path.

---

## Run Stage 2

Open a new terminal (or deactivate the Stage 1 environment), then:

```bash
cd stage-2
python -m venv .venv
```

Activate it using the platform-specific command above, then install dependencies:

```bash
pip install -r requirements.txt
```

### Option A – Run the complete pipeline

```bash
python scripts/run_pipeline.py
```

This runs all five modules, performs the included fidelity checks, creates a Delhi subgroup, and writes the generated artifacts into `stage-2/data/`.

### Option B – Run only the statistical learning module

```bash
python scripts/run_module1.py
```

This loads the sample customer data, learns a dataset profile, saves `data/dataset_profile.json`, and prints a column-by-column summary.

### Option C – Regenerate the sample customer dataset

```bash
python scripts/generate_sample_data.py
```

This script creates the sample customer CSV used by the Stage 2 demos. It uses a fixed NumPy random generator seed and defines relationships among demographic, income, shopping, satisfaction, churn, and loyalty-related columns.

Running it overwrites `stage-2/data/sample_customers.csv`.

---

## Run the tests

From inside `stage-2`, install the requirements and run:

```bash
python -m pytest -v
```

The tests cover:

- Column classification and statistical learning.
- Distribution fitting and learned probabilities.
- Numeric and categorical dependency detection.
- Synthetic generation shape, reproducibility, value ranges, and selected relationships.
- Conditional generation for categorical, boolean, numeric, and combined conditions.
- CSV and Parquet export behaviour.

The checked-in test suite was run against this repository snapshot with **40 passed and 1 skipped**. The skipped test is the Parquet round-trip test when `pyarrow` is not installed; install the Stage 2 requirements to enable it.

---

## Data and generated artifacts

### Stage 1

`stage-1/data/raw/students.csv` is the sample input dataset for the data-intelligence demonstration.

### Stage 2

| File | Purpose |
|---|---|
| `data/sample_customers.csv` | Sample customer dataset used as the source population for the demo pipeline. |
| `data/dataset_profile.json` | Learned per-column statistical profile. |
| `data/dependencies.json` | Learned relationships between columns. |
| `data/synthetic_population.csv` | Generated synthetic population in CSV format. |
| `data/synthetic_population.parquet` | Generated synthetic population in Parquet format. |
| `data/subgroup_delhi_20_30.csv` | Generated subgroup matching the demo's age and city conditions. |
| `data/dataset_profile.json` | Recreated by the Module 1 and full-pipeline scripts. |

The sample customer generator creates a synthetic example population with customer attributes such as age, occupation, income, city/state, product category, device type, payment preference, referral source, order frequency, spend per order, churn status, activity, tenure, and loyalty points. It also injects a small amount of missing data to exercise the learning pipeline.

---

## Technical design notes and limitations

- **No row-level copying:** Stage 2 learns aggregate statistical profiles and selected dependencies; it does not intentionally sample complete original rows.
- **Identifier handling:** Identifiers are excluded from behavioural learning. The generator creates new identifier values using aggregate range information.
- **Relationship coverage is selective:** Stage 2 models numeric correlations, selected categorical associations, and one categorical partner for each numeric column. It does not learn every possible higher-order dependency.
- **Conditional generation uses rejection sampling:** Rare subgroups may return fewer records than requested after the maximum attempts.
- **Datetime generation is uniform over the observed range:** It does not currently learn seasonality or non-uniform time patterns.
- **Numeric conditional generation uses a normal approximation:** For a numeric column conditioned on a categorical partner, the generator samples from a normal distribution using the category-specific mean and standard deviation, then clips to the observed global range.
- **Missingness is profiled but not fully reproduced as a learned missing-data mechanism:** The current generator's main sampling paths do not explicitly recreate each column's learned missing fraction.
- **Fidelity checks are limited:** The demo compares selected means, category proportions, and one correlation. It does not provide a full distributional, downstream-task, fairness, or privacy evaluation.
- **Synthetic does not automatically mean anonymous:** Do not use sensitive source data without appropriate authorisation, safeguards, and privacy review. The repository does not implement differential privacy.
- **Stage 1 and Stage 2 are separate workflows:** Stage 1 is a descriptive data-analysis script; Stage 2 is the synthetic-population package. The checked-in source does not currently connect Stage 1 outputs directly into Stage 2.

---

## Contributing

Contributions are welcome. A useful contribution should:

1. Explain the problem being addressed.
2. Keep the Stage 1 and Stage 2 responsibilities clear.
3. Add or update tests for changed behaviour.
4. Document new parameters, assumptions, and limitations.
5. Avoid describing a feature as implemented unless it exists in the source and has been verified.

For changes to Stage 2, run the test suite from the `stage-2/` directory before submitting a pull request.

---

## License

No license file was present in the repository snapshot reviewed for this README. Until a license is added by the project owner, do not assume that the code is licensed for unrestricted reuse.
