"""
Pytest configuration.

Makes the `population` package importable no matter where pytest is
invoked from (repo root or inside stage-2), by adding this directory
to Python's import path.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
