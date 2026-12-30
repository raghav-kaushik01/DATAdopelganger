"""
Module 5 — Export Engine

Lets users generate a requested number of records and save them as CSV or
Parquet, so synthetic data is usable outside the application.

Parquet is a columnar format: smaller files, faster reads, and it preserves
data types. It requires the free, open-source `pyarrow` library.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .generator import SyntheticGenerator


def export_dataset(df: pd.DataFrame, path: str, fmt: str = "csv") -> str:
    """Save a DataFrame to a file in the requested format.

    Args:
        df: the DataFrame to save.
        path: output file path.
        fmt: "csv" or "parquet".

    Returns:
        The path of the saved file.
    """
    fmt = fmt.lower().strip()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "csv":
        df.to_csv(path, index=False)
    elif fmt == "parquet":
        try:
            import pyarrow  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "Parquet export requires pyarrow. Install with: pip install pyarrow"
            ) from e
        df.to_parquet(path, index=False)
    else:
        raise ValueError(f"Unsupported format '{fmt}'. Use 'csv' or 'parquet'.")

    return str(path)


def generate_and_export(
    generator: SyntheticGenerator,
    count: int,
    path: str,
    fmt: str = "csv",
    conditions: dict = None,
) -> tuple:
    """Chain generation (Module 3/4) + export (Module 5).

    Args:
        generator: a configured SyntheticGenerator.
        count: number of records to generate.
        path: output file path.
        fmt: "csv" or "parquet".
        conditions: optional conditions (uses Module 4 when provided).

    Returns:
        (df, saved_path) — the generated DataFrame and the file path.
    """
    if conditions:
        from .conditional import generate_conditional
        df = generate_conditional(generator, count, conditions)
    else:
        df = generator.generate(count)
    saved_path = export_dataset(df, path, fmt)
    return df, saved_path
