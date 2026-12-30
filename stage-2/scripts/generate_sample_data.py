"""
Generate a realistic, LARGE sample customer dataset with a rich dependency
network (for testing and demonstrating Stage 2).

Scale: 20,000 rows x 21 columns.

The dependencies are intentionally realistic and multi-layered so Stage 2 has
real relationships to learn:

  city            -> state (each city belongs to one state)
  age             -> occupation, marital_status, product_category,
                    device_type, preferred_payment, referral_source
  city, age, occupation -> income
  income          -> discount_sensitivity, satisfaction, membership_tier,
                    spend_per_order
  income, discount_sensitivity -> satisfaction
  membership_tier, income, age -> orders_per_month
  satisfaction, income        -> churned
  churned        -> is_active
  signup_date    -> tenure_months
  orders_per_month, membership_tier -> loyalty_points

Rare subgroups are included deliberately (a small city, rare categories) so
the fidelity check can verify they survive synthetic generation.

Run:  python scripts/generate_sample_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

rng = np.random.default_rng(42)

N = 20000

# ---------------------------------------------------------------------------
# 1. city (categorical, imbalanced) + rare city (Chandigarh ~0.15%)
# ---------------------------------------------------------------------------
CITIES = ["Delhi", "Mumbai", "Bangalore", "Chennai", "Hyderabad", "Kolkata", "Chandigarh"]
CITY_WEIGHTS = [0.245, 0.215, 0.175, 0.125, 0.135, 0.103, 0.002]  # sum = 1; Chandigarh is rare
CITY_STATE = {
    "Delhi": "Delhi", "Mumbai": "Maharashtra", "Bangalore": "Karnataka",
    "Chennai": "Tamil Nadu", "Hyderabad": "Telangana",
    "Kolkata": "West Bengal", "Chandigarh": "Punjab",
}
CITY_INCOME_MULT = {
    "Delhi": 1.25, "Mumbai": 1.20, "Bangalore": 1.00,
    "Chennai": 0.85, "Hyderabad": 0.90, "Kolkata": 0.80, "Chandigarh": 0.95,
}

city = rng.choice(CITIES, size=N, p=CITY_WEIGHTS)
state = np.array([CITY_STATE[c] for c in city])  # deterministic dependency

# ---------------------------------------------------------------------------
# 2. age (numeric, clipped normal)
# ---------------------------------------------------------------------------
age = np.clip(rng.normal(35, 12, N), 18, 80).round(0)

# ---------------------------------------------------------------------------
# 3. occupation (depends on age)
# ---------------------------------------------------------------------------
def _occupation_for(age_values):
    out = np.empty_like(age_values, dtype=object)
    for i, a in enumerate(age_values):
        if a < 22:
            out[i] = rng.choice(["Student", "Unemployed"], p=[0.85, 0.15])
        elif a <= 60:
            out[i] = rng.choice(["Salaried", "Self-Employed", "Unemployed"],
                                p=[0.68, 0.25, 0.07])
        else:
            out[i] = rng.choice(["Retired", "Salaried", "Self-Employed"],
                                p=[0.75, 0.12, 0.13])
    return out

occupation = _occupation_for(age)
OCCUPATION_INCOME_MULT = {
    "Student": 0.45, "Salaried": 1.0, "Self-Employed": 1.4,
    "Retired": 0.7, "Unemployed": 0.35,
}

# ---------------------------------------------------------------------------
# 4. income (depends on city, age, occupation)
# ---------------------------------------------------------------------------
base_income = rng.lognormal(10.5, 0.5, N)
income = (
    base_income
    * np.array([CITY_INCOME_MULT[c] for c in city])
    * np.array([OCCUPATION_INCOME_MULT[o] for o in occupation])
    + (age - 35) * 400
)
income = np.maximum(income, 3000)

# ---------------------------------------------------------------------------
# 5. marital_status (depends on age)
# ---------------------------------------------------------------------------
def _marital_for(age_values):
    out = np.empty_like(age_values, dtype=object)
    for i, a in enumerate(age_values):
        if a < 23:
            out[i] = rng.choice(["Single"], p=[1.0])
        elif a <= 40:
            out[i] = rng.choice(["Single", "Married"], p=[0.35, 0.65])
        elif a <= 60:
            out[i] = rng.choice(["Single", "Married", "Divorced"], p=[0.1, 0.82, 0.08])
        else:
            out[i] = rng.choice(["Married", "Divorced", "Widowed"], p=[0.55, 0.15, 0.30])
    return out

marital_status = _marital_for(age)

# ---------------------------------------------------------------------------
# 6. discount_sensitivity (1-5, depends on income: lower income -> more sensitive)
# ---------------------------------------------------------------------------
income_norm = (income - income.min()) / (income.max() - income.min())
discount_sensitivity = np.clip(
    5 - 3.2 * income_norm + rng.normal(0, 0.9, N), 1, 5
).round(0)

# ---------------------------------------------------------------------------
# 7. satisfaction (1-5, depends on income + discount_sensitivity)
# ---------------------------------------------------------------------------
satisfaction = np.clip(
    1
    + 3.0 * stats.norm.cdf((income_norm - 0.5) * 2.2)
    - 0.6 * (discount_sensitivity - 3)
    + rng.normal(0, 0.7, N),
    1, 5,
).round(0)

# ---------------------------------------------------------------------------
# 8. membership_tier (depends on income rank)
# ---------------------------------------------------------------------------
income_rank = pd.Series(income).rank(pct=True).to_numpy()
tier = np.where(
    income_rank > 0.93, "Platinum",
    np.where(income_rank > 0.79, "Gold",
             np.where(income_rank > 0.56, "Silver", "Bronze")),
)
# add noise so it isn't perfectly deterministic
flip = rng.random(N) < 0.06
tier = tier.copy()
tier[flip] = np.where(
    tier[flip] == "Bronze", "Silver",
    np.where(tier[flip] == "Silver", "Bronze",
             np.where(tier[flip] == "Gold", "Platinum", "Gold")),
)

# ---------------------------------------------------------------------------
# 9. product_category (depends on age)
# ---------------------------------------------------------------------------
CATEGORIES = ["Electronics", "Fashion", "Home", "Beauty", "Grocery", "Sports"]
cat_probs = {
    "young": [0.34, 0.26, 0.09, 0.12, 0.11, 0.08],
    "mid":   [0.24, 0.22, 0.17, 0.13, 0.16, 0.08],
    "older": [0.16, 0.18, 0.26, 0.12, 0.22, 0.06],
}
age_group = np.where(age < 25, "young", np.where(age < 45, "mid", "older"))
product_category = np.array([
    rng.choice(CATEGORIES, p=cat_probs[g]) for g in age_group
])

# ---------------------------------------------------------------------------
# 10. device_type (depends on age: younger -> mobile)
# ---------------------------------------------------------------------------
device_probs = {
    "young": [0.82, 0.10, 0.08],
    "mid":   [0.68, 0.24, 0.08],
    "older": [0.48, 0.40, 0.12],
}
device_type = np.array([
    rng.choice(["Mobile", "Desktop", "Tablet"], p=device_probs[g])
    for g in age_group
])

# ---------------------------------------------------------------------------
# 11. preferred_payment (depends on age + city)
# ---------------------------------------------------------------------------
def _payment_for(a, c):
    p = {"young": [0.70, 0.12, 0.10, 0.08],
         "mid":   [0.58, 0.20, 0.14, 0.08],
         "older": [0.38, 0.34, 0.20, 0.08]}[
        "young" if a < 25 else "mid" if a < 45 else "older"
    ]
    if c == "Delhi" or c == "Mumbai":
        p = [0.74, 0.12, 0.08, 0.06]
    return rng.choice(["UPI", "Card", "Cash", "Wallet"], p=p)

preferred_payment = np.array([_payment_for(a, c) for a, c in zip(age, city)])

# ---------------------------------------------------------------------------
# 12. referral_source (depends on age)
# ---------------------------------------------------------------------------
referral_probs = {
    "young": [0.30, 0.40, 0.14, 0.16],
    "mid":   [0.22, 0.24, 0.26, 0.28],
    "older": [0.28, 0.16, 0.34, 0.22],
}
referral_source = np.array([
    rng.choice(["Friend", "Social Media", "Search", "Ad"],
               p=referral_probs[g]) for g in age_group
])

# ---------------------------------------------------------------------------
# 13. orders_per_month (depends on membership_tier, income, age)
# ---------------------------------------------------------------------------
tier_orders = {"Bronze": 2.5, "Silver": 3.5, "Gold": 5.0, "Platinum": 6.5}
orders = rng.poisson(
    lam=np.array([tier_orders[t] for t in tier])
    * (0.8 + 0.4 * income_norm)
    * np.where(age < 30, 1.15, 1.0)
    + rng.normal(0, 0.3, N),
)

# ---------------------------------------------------------------------------
# 14. spend_per_order (depends on income + city)
# ---------------------------------------------------------------------------
spend_per_order = np.round(
    rng.lognormal(7.5, 0.55, N)
    * (0.8 + 0.7 * income_norm)
    * np.array([CITY_INCOME_MULT[c] for c in city]) ** 0.5,
    2,
)

# ---------------------------------------------------------------------------
# 15. churned (depends on satisfaction + income)
# ---------------------------------------------------------------------------
churn_prob = 1 / (1 + np.exp(
    -(2.6 - satisfaction) * 1.4 - (income_norm - 0.5) * 2.0 + rng.normal(0, 0.5, N)
))
churned = rng.random(N) < churn_prob

# ---------------------------------------------------------------------------
# 16. is_active (mostly the inverse of churned)
# ---------------------------------------------------------------------------
is_active = (~churned).copy()
is_active = np.where(rng.random(N) < 0.10, rng.random(N) < 0.4, is_active)

# ---------------------------------------------------------------------------
# 17. signup_date + tenure_months (tenure derived from signup date)
# ---------------------------------------------------------------------------
signup_date = pd.Timestamp("2020-01-01") + pd.to_timedelta(
    rng.integers(0, 6 * 365, N), unit="D"
)
tenure_months = (
    (pd.Timestamp("2026-01-01") - signup_date).days / 30.44
).round(0)

# ---------------------------------------------------------------------------
# 18. loyalty_points (depends on orders_per_month + membership_tier)
# ---------------------------------------------------------------------------
tier_points = {"Bronze": 1.0, "Silver": 2.0, "Gold": 3.5, "Platinum": 5.0}
loyalty_points = np.round(
    orders * np.array([tier_points[t] for t in tier]) * (0.9 + 0.3 * income_norm)
    + rng.normal(0, 5, N),
    0,
).astype(int)

df = pd.DataFrame({
    "customer_id": np.arange(100001, 100001 + N),
    "age": age,
    "occupation": occupation,
    "marital_status": marital_status,
    "income": income,
    "discount_sensitivity": discount_sensitivity,
    "satisfaction": satisfaction,
    "membership_tier": tier,
    "city": city,
    "state": state,
    "product_category": product_category,
    "device_type": device_type,
    "preferred_payment": preferred_payment,
    "referral_source": referral_source,
    "orders_per_month": orders,
    "spend_per_order": spend_per_order,
    "churned": churned,
    "is_active": is_active,
    "tenure_months": tenure_months,
    "loyalty_points": loyalty_points,
    "signup_date": signup_date,
})

# Inject missing values (a few per column, proportional to column count).
df.loc[rng.choice(N, 80, replace=False), "income"] = np.nan
df.loc[rng.choice(N, 60, replace=False), "city"] = np.nan
df.loc[rng.choice(N, 40, replace=False), "satisfaction"] = np.nan
df.loc[rng.choice(N, 30, replace=False), "occupation"] = np.nan

out = Path(__file__).resolve().parent.parent / "data" / "sample_customers.csv"
out.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(out, index=False)

print(f"Saved {len(df)} rows x {df.shape[1]} columns -> {out}")
print(f"\nDependency network baked in ({11} major links, multi-driver on several):")
print("  city -> state (deterministic)")
print("  age -> occupation, marital_status, product_category, device_type,")
print("       preferred_payment, referral_source")
print("  city, age, occupation -> income")
print("  income -> discount_sensitivity, satisfaction, membership_tier, spend_per_order")
print("  income + discount_sensitivity -> satisfaction")
print("  membership_tier, income, age -> orders_per_month")
print("  satisfaction + income -> churned")
print("  churned -> is_active")
print("  signup_date -> tenure_months")
print("  orders_per_month, membership_tier -> loyalty_points")
print("\nRare subgroups included: Chandigarh city (~0.15%), rare occupation/age groups.")
