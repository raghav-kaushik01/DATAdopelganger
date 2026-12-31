"""Fixes two bugs in stage-4/business/scenarios.py. Run once from the project root."""
from pathlib import Path

path = Path("stage-4/business/scenarios.py")
src = path.read_bytes().decode("utf-8")
if "INCOME_SPEND_ELASTICITY" in src:
    raise SystemExit("Already fixed, nothing to do.")

fixes = [
    # new constant. ASSUMPTION: +10% income -> +5% spend per order
    ("from .pricing import BASE_ELASTICITY, _normalise, _revenue",
     "from .pricing import BASE_ELASTICITY, _normalise, _revenue\n\nINCOME_SPEND_ELASTICITY = 0.5"),
    # bug 1: income was re-scaled to 0-1 after the change; use the original range
    ('- 0.3 * _normalise(work["income"])',
     '- 0.3 * (work["income"] - df["income"].min()) / max(df["income"].max() - df["income"].min(), 1)'),
    ('spend = work["spend_per_order"] * (1.0 + price_change)',
     'spend = work["spend_per_order"] * (1.0 + price_change) * (1.0 + INCOME_SPEND_ELASTICITY * income_change)'),
    # bug 2: noise averaged about 2.05x; now it averages 1.0
    ("demand_noise = 1.0 + rng.lognormal(0.0, 0.30, len(work))",
     "demand_noise = rng.lognormal(-0.30 ** 2 / 2, 0.30, len(work))"),
]
for old, new in fixes:
    if src.count(old) != 1:
        raise SystemExit(f"Could not find this line, so nothing was changed: {old}")
    src = src.replace(old, new)

path.with_suffix(".py.bak").write_bytes(path.read_bytes())
path.write_bytes(src.encode("utf-8"))
print("Fixed. Backup saved as scenarios.py.bak")
