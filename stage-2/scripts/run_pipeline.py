"""
End-to-end pipeline demo for Stage 2:

    Module 1 -> profile of the real population
    Module 2 -> dependencies between columns
    Module 3 -> synthetic population
    Fidelity  -> synthetic vs real patterns (the "does it behave like the real
                 population?" check)
    Module 4 -> conditional generation (a specific subgroup)
    Module 5 -> export to CSV and Parquet

Run:  python scripts/run_pipeline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from population.learner import learn_dataset           # Module 1
from population.dependencies import learn_dependencies  # Module 2
from population.generator import SyntheticGenerator     # Module 3
from population.conditional import generate_conditional  # Module 4
from population.exporter import generate_and_export     # Module 5

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REAL_CSV = DATA_DIR / "sample_customers.csv"
PROFILE_JSON = DATA_DIR / "dataset_profile.json"
DEP_JSON = DATA_DIR / "dependencies.json"


def fidelity_report(real: pd.DataFrame, synthetic: pd.DataFrame, profile) -> None:
    """Compare synthetic patterns against the real ones (Module 1 profile)."""
    print("\n" + "=" * 72)
    print("FIDELITY CHECK: synthetic vs real")
    print("=" * 72)

    # 1. numeric means
    print("\nNumeric means (real -> synthetic):")
    for col, p in profile.columns.items():
        if p.column_type == "numeric":
            r_mean = real[col].mean()
            s_mean = synthetic[col].mean()
            diff = abs(r_mean - s_mean)
            print(f"  {col:<20s} {r_mean:12.2f} -> {s_mean:12.2f}  (diff {diff:.2f})")

    # 2. categorical proportions
    print("\nCategorical proportions (top 2 categories):")
    for col, p in profile.columns.items():
        if p.column_type == "categorical":
            r = real[col].astype(str).value_counts(normalize=True).head(2)
            s_full = synthetic[col].astype(str).value_counts(normalize=True)
            for cat in r.index:
                r_pct = r.get(cat, 0) * 100
                s_pct = s_full.get(cat, 0) * 100  # look up over all categories
                print(f"  {col:<20s} {str(cat):<12s} {r_pct:6.1f}% -> {s_pct:6.1f}%")

    # 3. a dependency: churned vs satisfaction correlation
    if "churned" in synthetic and "satisfaction" in synthetic:
        r_corr = real["churned"].astype(int).corr(real["satisfaction"])
        s_corr = synthetic["churned"].astype(int).corr(synthetic["satisfaction"])
        print(f"\nDependency check: churned vs satisfaction correlation")
        print(f"  real: {r_corr:+.3f}   synthetic: {s_corr:+.3f}")
    print("=" * 72)


def main() -> None:
    real = pd.read_csv(REAL_CSV)
    print(f"Loaded real dataset: {real.shape[0]} rows x {real.shape[1]} columns\n")

    # ---------------- Module 1 ----------------
    profile = learn_dataset(real, dataset_name="sample_customers")
    profile.save(PROFILE_JSON)
    print(f"[Module 1] Profile learned and saved -> {PROFILE_JSON.name}")

    # ---------------- Module 2 ----------------
    deps = learn_dependencies(real, profile)
    import json
    DEP_JSON.write_text(json.dumps(deps, indent=2, default=str), encoding="utf-8")
    print(f"[Module 2] Dependencies learned:")
    print(f"   numeric correlations: {len(deps['numeric_correlation'])} columns")
    print(f"   categorical dependencies: {len(deps['cat_cat_dependencies'])}")
    print(f"   numeric<-categorical: {len(deps['cat_num_dependencies'])}")
    print(f"   saved -> {DEP_JSON.name}")

    # ---------------- Module 3 ----------------
    generator = SyntheticGenerator(profile, deps, seed=7)
    synthetic = generator.generate(5000)
    print(f"\n[Module 3] Generated synthetic population: {synthetic.shape[0]} rows")

    # ---------------- Fidelity ----------------
    fidelity_report(real, synthetic, profile)

    # ---------------- Module 4 ----------------
    subgroup = generate_conditional(
        generator,
        count=1000,
        conditions={"age": {"min": 20, "max": 30}, "city": "Delhi"},
    )
    print(f"\n[Module 4] Conditional generation: 'age 20-30 AND city=Delhi'")
    print(f"   -> {len(subgroup)} records, avg age {subgroup['age'].mean():.1f}, "
          f"100% Delhi: {(subgroup['city'] == 'Delhi').all()}")

    # ---------------- Module 5 ----------------
    csv_df, csv_path = generate_and_export(
        generator, 5000, str(DATA_DIR / "synthetic_population.csv"), "csv"
    )
    parquet_df, parquet_path = generate_and_export(
        generator, 5000, str(DATA_DIR / "synthetic_population.parquet"), "parquet"
    )
    subgroup_df, subgroup_path = generate_and_export(
        generator, 1000, str(DATA_DIR / "subgroup_delhi_20_30.csv"), "csv",
        conditions={"age": {"min": 20, "max": 30}, "city": "Delhi"},
    )
    print(f"\n[Module 5] Exports saved:")
    print(f"   {csv_path}  ({len(csv_df)} rows)")
    print(f"   {parquet_path}  ({len(parquet_df)} rows)")
    print(f"   {subgroup_path}  ({len(subgroup_df)} rows)")

    print("\nPipeline complete. All 5 modules working end-to-end.")


if __name__ == "__main__":
    main()
