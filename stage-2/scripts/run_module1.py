"""
Demo: load the sample CSV, learn its statistical profile, save it, and print
a human-readable summary.

Run:  python scripts/run_module1.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from population.learner import learn_dataset  # noqa: E402

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_customers.csv"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "dataset_profile.json"


def print_profile(profile) -> None:
    print("=" * 72)
    print(f"Dataset: {profile.dataset_name}")
    print(f"Rows: {profile.n_rows} | Columns: {profile.n_columns} | "
          f"Overall missing: {profile.missing_overall:.2%}")
    print("=" * 72)

    for col, p in profile.columns.items():
        print(f"\n[{col}]  type={p.column_type}  "
              f"missing={p.missing_fraction:.1%}  unique={p.n_unique}")
        for note in p.notes:
            print(f"   note: {note}")

        if p.numeric:
            d = p.numeric.get("distribution")
            print(f"   stats: mean={p.numeric['mean']:.2f} "
                  f"std={p.numeric['std']:.2f} "
                  f"range=[{p.numeric['min']:.2f}, {p.numeric['max']:.2f}]")
            if d:
                print(f"   distribution: {d['family']}  "
                      f"params={[round(x, 4) for x in d['params']]}  AIC={d['aic']:.1f}")
            else:
                print("   distribution: (not fitted)")

        if p.categorical:
            print(f"   categories: {p.categorical['n_categories']}  "
                  f"mode={p.categorical['mode']}  "
                  f"entropy={p.categorical['entropy']:.3f}")
            top = sorted(p.categorical["probabilities"].items(),
                         key=lambda kv: kv[1], reverse=True)[:3]
            print("   top probs: " + ", ".join(f"{k}={v:.2%}" for k, v in top))

        if p.datetime:
            print(f"   range: {p.datetime.get('min_epoch')} -> {p.datetime.get('max_epoch')}")

        if p.boolean:
            print(f"   P(True) = {p.boolean['p_true']:.3f}")

    print("\n" + "=" * 72)
    print(f"Profile saved to: {OUT_PATH}")


if __name__ == "__main__":
    df = pd.read_csv(DATA_PATH)
    profile = learn_dataset(df, dataset_name="sample_customers")
    profile.save(OUT_PATH)
    print_profile(profile)
