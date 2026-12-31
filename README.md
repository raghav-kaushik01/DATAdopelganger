# DATA Doppelgänger

**Profile customer data, generate a synthetic population, evaluate it, and test business ideas on it through a web app with a 3D city.**

| Part | What it does |
|---|---|
| Stage 1: Data Intelligence | Console report on a CSV: column types, quality, statistics, distributions, correlations, insights |
| Stage 2: Synthetic Population | Learns distributions and dependencies, generates synthetic records, exports CSV or Parquet |
| Stage 3: Evaluation and Trust | Scores synthetic data against real data and writes a trust report |
| Stage 4: Business Simulation | Segmentation, pricing, churn and retention, what-if scenarios, dashboard |
| Web app (`server.py`, `screen1/`) | Product launch form, results analysis and a 3D city view |

> **Important:** Synthetic records and simulation outputs are model estimates, not real customers, actual sales or guaranteed forecasts.

## Quick start

Python 3.10 or newer is recommended.

```bash
git clone https://github.com/raghav-kaushik01/DATAdopelganger.git
cd DATAdopelganger
python -m venv venv
# Windows PowerShell:  .\venv\Scripts\Activate.ps1
# macOS / Linux:       source venv/bin/activate
pip install -r requirements/requirements.txt
python server.py
```

Wait for `Open http://localhost:8080` (the server first generates the population and trains the churn models). The 3D pages load Three.js and fonts from the internet. Do not use `python -m http.server`: it cannot answer the results requests.

## Repository structure

```text
DATAdopelganger/
├── requirements/requirements.txt   # dependencies for all stages
├── server.py                       # serves screen1/ and POST /api/results
├── apply_fixes.py                  # optional fix for stage-4 scenarios.py
├── screen1/                        # form, results page, 3D city
├── stage-1/   main.py, engine/, data/
├── stage-2/   population/, scripts/, tests/, data/
├── stage-3/   evaluation/, test_stage3.py, trust_report.txt
└── stage-4/   business/, scripts/, tests/, data/
```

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

Stage 1 is currently a command-line analysis script. Although the requirements file includes Streamlit and visualisation packages, the checked-in `main.py` does not launch a Streamlit interface.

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

## Stage 3: Evaluation and Trust Engine

Modules in `stage-3/evaluation/` compare real and synthetic data on statistical fidelity, distributions, correlations, ML utility, privacy risk and fairness, and produce a weighted trust score and report.

`test_stage3.py` is a demonstration that creates its own 200-row **student** dataset. The checked-in `trust_report.txt` therefore does **not** validate the customer population used by Stage 4 or the web app.

## Stage 4: Business Simulation

`stage-4/scripts/run_stage4.py` generates 5,000 synthetic customers with Stage 2, then runs:

| Module | Purpose |
|---|---|
| `segmentation.py` | K-Means, hierarchical or DBSCAN clustering with segment labels |
| `pricing.py` | Price changes, discounts, loyalty rewards, subscriptions |
| `churn.py` | Logistic regression, random forest and gradient boosting churn models; retention simulation |
| `scenarios.py` | Monte Carlo what-if scenarios |
| `dashboard.py` | Text dashboard and `data/dashboard_report.json` |

## Web app

1. Enter a product, price, discount, target segment, marketing multiplier, retention effectiveness (0 to 1) and monthly subscription price.
2. **Show results** gives predicted buyers and revenue, a segment breakdown, churn, subscription revenue, and price, marketing and retention comparisons.
3. **Launch** opens the 3D city. It animates a small representative crowd; its purchase counters are visual only, and the shopper profiles are randomly generated.

Assumptions used by `server.py`:

- Stage 4 has no adoption model for a new product, so the server assumes at most 25% of customers would try it (`MAX_TRIAL_RATE`), falling as price rises relative to each customer's spend.
- Each doubling of marketing adds 15% to demand.
- No costs are included, so revenue is not profit.

## Run each stage

From the repository root, with the environment active:

```bash
cd stage-1 && python main.py                # must run from inside stage-1
cd ../stage-2 && python scripts/run_pipeline.py
cd ../stage-3 && python test_stage3.py      # overwrites trust_report.txt
cd ../stage-4 && python scripts/run_stage4.py
```

Stage 2 also has `scripts/run_module1.py` (profile only) and `scripts/generate_sample_data.py` (overwrites the sample customer CSV).

## Run the tests

```bash
cd stage-2 && python -m pytest -q    # 41 tests
cd ../stage-4 && python -m pytest -q # 27 tests
```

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
- **Stage 1 is standalone:** its output is not fed into Stage 2. Stage 4 and the web app do use Stage 2's generator.
- **Known issues in `stage-4/business/scenarios.py`:** the demand noise roughly doubles absolute scenario revenue, and changing income has no effect. Run `python apply_fixes.py` from the root to fix both; it assumes +10% income gives +5% spend per order. The web app reports only relative change from this module.

---

## Contributing

Contributions are welcome. A useful contribution should:

1. Explain the problem being addressed.
2. Keep the responsibilities of each stage clear.
3. Add or update tests for changed behaviour.
4. Document new parameters, assumptions, and limitations.
5. Avoid describing a feature as implemented unless it exists in the source and has been verified.

For changes to Stage 2 or Stage 4, run that stage's tests before submitting a pull request.

---

## License

No license file was present in the repository snapshot reviewed for this README. Until a license is added by the project owner, do not assume that the code is licensed for unrestricted reuse.