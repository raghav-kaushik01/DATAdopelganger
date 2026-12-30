"""
Data structures for learned dataset profiles.

Module 1 (Statistical Learning Engine) outputs a DatasetProfile.
Module 3 (Synthetic Generation Engine) will consume it to generate records.

Keeping these structures explicit (instead of loose dicts everywhere) makes the
contract between modules clear and the code easier to test and debug.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class ColumnProfile:
    """Everything Module 1 learns about a single column.

    Only the field matching the column type is populated:
      - numeric     -> `numeric`
      - categorical -> `categorical`
      - datetime    -> `datetime`
      - boolean     -> `boolean`
      - identifier  -> nothing fitted (no behaviour to learn)
    """

    name: str
    column_type: str                    # numeric | categorical | datetime | boolean | identifier
    missing_fraction: float            # fraction of missing values in this column
    n_unique: int                      # number of distinct non-null values
    numeric: Dict[str, Any] = field(default_factory=dict)
    categorical: Dict[str, Any] = field(default_factory=dict)
    datetime: Dict[str, Any] = field(default_factory=dict)
    boolean: Dict[str, Any] = field(default_factory=dict)
    identifier: Dict[str, Any] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DatasetProfile:
    """The full learned profile of one dataset: metadata + one profile per column."""

    dataset_name: str
    n_rows: int
    n_columns: int
    columns: Dict[str, ColumnProfile]
    missing_overall: float
    generated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save(self, path: str | Path) -> None:
        """Serialize to JSON. This is the artifact Module 3 will load."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(path: str | Path) -> Dict[str, Any]:
        """Load a saved profile back as a plain dict (for Module 3 to consume)."""
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
