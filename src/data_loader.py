"""Load, validate and describe the approved cleaned dataset.

The dataset has one row per region x industry x survey year, as produced by the
Phase 1 cleaning. Nothing in this module changes the file or the loaded values.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

DEFAULT_DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "processed"
    / "cleaned_dataset.csv"
)

EXPECTED_YEARS: tuple[int, ...] = (2010, 2013, 2015, 2017, 2019, 2021)
DATA_STATUSES: tuple[str, ...] = ("value", "suppressed", "not_available")
GEO_LEVELS: tuple[str, ...] = ("national", "region")
NATIONAL_NAME = "Philippines"
TOTAL_INDUSTRY = "Information economy"
KEY_COLUMNS: tuple[str, ...] = ("year", "region", "industry")

COUNT_COLUMNS: tuple[str, ...] = (
    "number_of_establishments",
    "number_of_employees",
)

# The four computer and internet indicators used in Phases 4-6.
KEY_INDICATORS: dict[str, str] = {
    "computers": "pct_estab_computers_comm_equipment",
    "internet": "pct_estab_internet_access",
    "emp_computer": "pct_emp_using_computer",
    "emp_internet": "pct_emp_using_computer_internet",
}

_OTHER_INDICATORS: tuple[str, ...] = tuple(
    f"pct_estab_{suffix}"
    for suffix in (
        "web_presence",
        "intranet",
        "extranet",
        "wired_lan",
        "wireless_lan",
        "wan",
        "ecommerce_internet",
        "mobile_transactions",
        "use_internet_banking",
        "use_finance_accounting",
        "use_recruitment",
        "use_staff_training",
        "use_info_sharing_internal",
        "use_info_sharing_external",
        "use_email",
        "use_info_from_orgs",
        "use_customer_service",
        "use_online_delivery",
        "use_voip_video",
        "use_im_bulletin",
        "use_gov_info",
        "use_gov_forms_download",
        "use_gov_forms_submit",
        "use_gov_payments",
        "social_media",
    )
)

PERCENT_COLUMNS: tuple[str, ...] = (
    tuple(KEY_INDICATORS.values()) + _OTHER_INDICATORS
)

_INTEGER_COLUMNS = ("source_line", "year", "industry_level") + COUNT_COLUMNS
_BOOLEAN_COLUMNS = ("is_national_total", "is_leaf_industry")
_TEXT_COLUMNS = (
    "region",
    "region_short",
    "geo_level",
    "industry",
    "industry_parent",
    "data_status",
    "dq_flags",
    "geo_raw",
    "industry_raw",
)

# Column name -> expected kind, as listed in data_dictionary.csv.
COLUMN_KINDS: dict[str, str] = {
    **{column: "integer" for column in _INTEGER_COLUMNS},
    **{column: "boolean" for column in _BOOLEAN_COLUMNS},
    **{column: "text" for column in _TEXT_COLUMNS},
    **{column: "numeric" for column in PERCENT_COLUMNS},
}

REQUIRED_COLUMNS: tuple[str, ...] = tuple(COLUMN_KINDS)


class DataLoadError(Exception):
    """Raised when a file exists but cannot be read as a CSV dataset."""


class DataValidationError(ValueError):
    """Raised when a dataset does not have the expected structure or values."""


# --- loading ---
def load_dataset(
    path: str | Path | None = None, validate: bool = False
) -> pd.DataFrame:
    """Load the cleaned CSV dataset.

    Args:
        path: CSV file to read. Defaults to
            ``data/processed/cleaned_dataset.csv``.
        validate: If True, also run :func:`validate_dataset` and raise on
            errors.

    Returns:
        The dataset as a DataFrame. Blank cells are missing values, never zero.

    Raises:
        FileNotFoundError: The path does not exist.
        DataLoadError: The path cannot be read or parsed as a CSV file.
        DataValidationError: ``validate`` is True and validation fails.
    """
    file_path = Path(path) if path is not None else DEFAULT_DATA_PATH
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")
    if not file_path.is_file():
        raise DataLoadError(f"Dataset path is not a file: {file_path}")
    try:
        df = pd.read_csv(file_path, encoding="utf-8-sig")
    except pd.errors.EmptyDataError as error:
        raise DataLoadError(f"Dataset file is empty: {file_path}") from error
    except (pd.errors.ParserError, UnicodeDecodeError) as error:
        raise DataLoadError(
            f"Could not parse {file_path} as a UTF-8, comma-separated "
            f"CSV: {error}"
        ) from error
    except OSError as error:
        raise DataLoadError(f"Could not read {file_path}: {error}") from error
    if df.shape[1] < 2:
        raise DataLoadError(
            f"{file_path} has only one column. Is it comma-separated? "
            "(The raw PSA download uses semicolons; load the cleaned file.)"
        )
    if validate:
        validate_dataset(df, strict=True)
    return df


# --- validation ---
def is_empty(df: pd.DataFrame) -> bool:
    """Return True if the DataFrame has no rows or no columns."""
    return df.empty


def find_missing_columns(
    df: pd.DataFrame, required: Iterable[str] = REQUIRED_COLUMNS
) -> list[str]:
    """Return the required columns that are absent from ``df``."""
    return [column for column in required if column not in df.columns]


def _matches_kind(series: pd.Series, kind: str) -> bool:
    """Check one column against its expected kind. Fully blank columns pass."""
    values = series.dropna()
    if values.empty:
        return True
    if kind == "boolean":
        return pd.api.types.is_bool_dtype(values)
    if kind == "text":
        return not pd.api.types.is_numeric_dtype(values)
    if not pd.api.types.is_numeric_dtype(values) or pd.api.types.is_bool_dtype(
        values
    ):
        return False
    return kind != "integer" or bool((values % 1 == 0).all())


def check_data_types(df: pd.DataFrame) -> pd.DataFrame:
    """Compare actual column types with the expected kinds.

    Returns:
        One row per known column present in ``df``: ``column``, ``expected``,
        ``actual`` and ``ok``.
    """
    rows = [
        (column, kind, str(df[column].dtype), _matches_kind(df[column], kind))
        for column, kind in COLUMN_KINDS.items()
        if column in df.columns
    ]
    return pd.DataFrame(rows, columns=["column", "expected", "actual", "ok"])


def check_years(
    df: pd.DataFrame, expected: Iterable[int] = EXPECTED_YEARS
) -> dict[str, list[int]]:
    """Return the available, missing and unexpected survey years."""
    available = get_available_years(df)
    expected = list(expected)
    return {
        "available": available,
        "missing": [year for year in expected if year not in available],
        "unexpected": [year for year in available if year not in expected],
    }


def check_geography(df: pd.DataFrame) -> list[str]:
    """Return problems found in the region fields (empty list if none)."""
    _require(df, ("year", "region", "region_short", "geo_level"))
    problems = []
    if df[["region", "region_short", "geo_level"]].isna().any().any():
        problems.append("Blank values in region fields.")
    unknown = sorted(set(df["geo_level"].dropna()) - set(GEO_LEVELS))
    if unknown:
        problems.append(f"Unknown geo_level values: {unknown}")
    national_years = set(df.loc[df["region"] == NATIONAL_NAME, "year"])
    without = sorted(
        int(year) for year in set(df["year"].dropna()) - national_years
    )
    if without:
        problems.append(
            f"No national ({NATIONAL_NAME}) rows for years: {without}"
        )
    return problems


def check_industries(df: pd.DataFrame) -> list[str]:
    """Return problems found in the industry fields (empty list if none)."""
    _require(df, ("industry", "industry_level", "is_leaf_industry"))
    problems = []
    if (
        df[["industry", "industry_level", "is_leaf_industry"]]
        .isna()
        .any()
        .any()
    ):
        problems.append("Blank values in industry fields.")
    if TOTAL_INDUSTRY not in set(df["industry"]):
        problems.append(f"The '{TOTAL_INDUSTRY}' total is missing.")
    return problems


def _value_checks(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Check statuses, keys and value ranges. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    unknown = sorted(set(df["data_status"].dropna()) - set(DATA_STATUSES))
    if unknown or df["data_status"].isna().any():
        errors.append(f"Blank or unknown data_status values: {unknown}")

    duplicates = int(df.duplicated(list(KEY_COLUMNS)).sum())
    if duplicates:
        errors.append(f"{duplicates} duplicate year/region/industry records.")

    numbers = df[list(COUNT_COLUMNS + PERCENT_COLUMNS)].apply(
        pd.to_numeric, errors="coerce"
    )
    holding = int(
        numbers[df["data_status"] != "value"].notna().any(axis=1).sum()
    )
    if holding:
        errors.append(
            f"{holding} suppressed or unavailable rows contain numbers."
        )

    negative = int((numbers < 0).any(axis=1).sum())
    if negative:
        errors.append(f"{negative} rows contain negative values.")

    over = (numbers[list(PERCENT_COLUMNS)] > 100).any(axis=1)
    flagged = (
        df["dq_flags"].fillna("").astype(str).str.contains("pct_over_100")
    )
    if (over & ~flagged).any():
        errors.append(
            f"{int((over & ~flagged).sum())} unflagged rows exceed 100%."
        )
    if (over & flagged).any():
        warnings.append(
            f"{int((over & flagged).sum())} rows exceed 100% and are "
            "flagged pct_over_100."
        )
    return errors, warnings


def validate_dataset(
    df: pd.DataFrame, strict: bool = False
) -> dict[str, object]:
    """Run all structural and value checks.

    Args:
        df: Dataset to check. It is not modified.
        strict: If True, raise :class:`DataValidationError` when errors
            are found.

    Returns:
        ``{"is_valid": bool, "errors": list[str], "warnings": list[str]}``.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if is_empty(df):
        errors.append("Dataset is empty.")
    elif missing := find_missing_columns(df):
        errors.append(f"Missing required columns: {missing}")
    else:
        types = check_data_types(df)
        errors += [
            f"Column '{row.column}' should be {row.expected} "
            f"but is {row.actual}."
            for row in types[~types["ok"]].itertuples()
        ]
        if (
            "year" in set(types.loc[~types["ok"], "column"])
            or df["year"].isna().any()
        ):
            errors.append(
                "Column 'year' is invalid, so year checks were skipped."
            )
        else:
            years = check_years(df)
            if years["missing"]:
                errors.append(f"Missing survey years: {years['missing']}")
            if years["unexpected"]:
                warnings.append(
                    f"Unexpected survey years: {years['unexpected']}"
                )
            errors += check_geography(df)
        errors += check_industries(df)
        value_errors, value_warnings = _value_checks(df)
        errors += value_errors
        warnings += value_warnings

    if strict and errors:
        raise DataValidationError(
            "Dataset validation failed: " + " | ".join(errors)
        )
    return {"is_valid": not errors, "errors": errors, "warnings": warnings}


# --- information ---
def _require(df: pd.DataFrame, columns: Iterable[str]) -> None:
    """Raise a clear error if any of ``columns`` is missing."""
    missing = find_missing_columns(df, columns)
    if missing:
        raise DataValidationError(f"Missing required columns: {missing}")


def get_dimensions(df: pd.DataFrame) -> tuple[int, int]:
    """Return ``(rows, columns)``."""
    return df.shape


def get_column_names(df: pd.DataFrame) -> list[str]:
    """Return the column names in file order."""
    return list(df.columns)


def get_data_types(df: pd.DataFrame) -> pd.Series:
    """Return the pandas dtype of each column, as text."""
    return df.dtypes.astype(str)


def get_missing_counts(df: pd.DataFrame) -> pd.Series:
    """Return the number of missing values in each column."""
    return df.isna().sum()


def count_duplicates(df: pd.DataFrame) -> dict[str, int]:
    """Count fully duplicated rows and duplicated year/region/industry keys."""
    _require(df, KEY_COLUMNS)
    return {
        "full_rows": int(df.duplicated().sum()),
        "keys": int(df.duplicated(list(KEY_COLUMNS)).sum()),
    }


def get_available_years(df: pd.DataFrame) -> list[int]:
    """Return the survey years present, in ascending order."""
    _require(df, ("year",))
    return sorted(int(year) for year in df["year"].dropna().unique())


def get_regions(df: pd.DataFrame, include_national: bool = False) -> list[str]:
    """Return short region names in file order, including Negros Island."""
    _require(df, ("region_short", "geo_level"))
    rows = df if include_national else df[df["geo_level"] == "region"]
    return rows["region_short"].dropna().unique().tolist()


def get_industries(df: pd.DataFrame, leaf_only: bool = False) -> list[str]:
    """Return industry names in file order.

    Args:
        leaf_only: Keep only industries with no sub-industries.
    """
    _require(df, ("industry", "is_leaf_industry"))
    rows = df[df["is_leaf_industry"].astype(bool)] if leaf_only else df
    return rows["industry"].dropna().unique().tolist()
