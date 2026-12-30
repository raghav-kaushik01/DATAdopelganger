"""
Stage 2 — Synthetic Population Engine

Modules:
  1. Statistical Learning Engine   (learner)      - learns the population's behaviour
  2. Dependency Learning            (dependencies) - learns relationships between columns
  3. Synthetic Generation Engine    (generator)    - creates the synthetic population
  4. Conditional Generation         (conditional)  - generates a specific subgroup
  5. Export Engine                  (exporter)     - saves records as CSV / Parquet
"""

from .schema import ColumnProfile, DatasetProfile
from .column_classifier import classify_column
from .learner import learn_column, learn_dataset
from .dependencies import learn_dependencies
from .generator import SyntheticGenerator
from .conditional import generate_conditional
from .exporter import export_dataset, generate_and_export

__all__ = [
    "ColumnProfile",
    "DatasetProfile",
    "classify_column",
    "learn_column",
    "learn_dataset",
    "learn_dependencies",
    "SyntheticGenerator",
    "generate_conditional",
    "export_dataset",
    "generate_and_export",
]
