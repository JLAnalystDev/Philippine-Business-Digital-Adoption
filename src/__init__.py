"""Reusable code for the Philippine Business Digital Adoption Analysis.

Covers the 2010-2021 survey rounds.

Modules:
    data_loader: load, validate and describe the approved cleaned dataset.
    analysis: regional, industry, trend, gap and KPI calculations.

Run from the project root, for example::

    from src import load_dataset, scorecard

    df = load_dataset(validate=True)
    print(scorecard(df, by="region", year=2021))
"""

from .analysis import kpi_summary, national_trend, scorecard
from .data_loader import (
    DataLoadError,
    DataValidationError,
    load_dataset,
    validate_dataset,
)

__all__ = [
    "DataLoadError",
    "DataValidationError",
    "kpi_summary",
    "load_dataset",
    "national_trend",
    "scorecard",
    "validate_dataset",
]
