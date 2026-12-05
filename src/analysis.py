"""Reusable analysis functions, consistent with Phases 4-6.

Every function takes the cleaned dataset (see ``data_loader.load_dataset``) and
returns new objects; the input is never modified.

Definitions
-----------
Metrics
    ``computers`` and ``internet`` are shares of establishments (breadth).
    ``emp_computer`` and ``emp_internet`` are shares of employees (depth).
Regions
    Each region is its "Information economy" total. Negros Island Region
    (2015 only) is left out unless ``include_nir=True``.
Industries
    The national rows of the 10 detailed industries. "ICT-enabled services"
    (2021 only, outside the Information economy total) is left out unless
    ``include_ict_enabled=True``.
Gap
    Group value minus the national Information economy value in the same year,
    in percentage points (pp), rounded to 1 decimal. Negative means behind.
Rank
    1 = lowest. Only groups with at least ``min_base`` establishments are
    ranked.
Analysis view
    Only rows with ``data_status == "value"``. Employee percentages on rows
    flagged ``pct_over_100`` are treated as missing.

All results are descriptive. None of them shows cause.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

from .data_loader import (
    COUNT_COLUMNS,
    DATA_STATUSES,
    KEY_COLUMNS,
    KEY_INDICATORS,
    NATIONAL_NAME,
    TOTAL_INDUSTRY,
    DataValidationError,
    find_missing_columns,
)

# Analyst choices approved in Phase 5.
MIN_BASE = 10
LAG_BREADTH_PP = 2.0
LAG_DEPTH_PP = 10.0
COVERAGE_MIN = 85.0
EARLY_ROUNDS = (2010, 2013)
LATE_ROUNDS = (2019, 2021)

ICT_ENABLED = "Information and Communication Technology-Enabled Services"
ICT_MANUFACTURING = "ICT manufacturing industries"
NEGROS = "Negros Island Region"
NCR = "NCR"
NOT_COMPARABLE_2015 = ("Western Visayas", "Central Visayas", NEGROS)

METRICS = tuple(KEY_INDICATORS)
_EMPLOYEE_METRICS = ("emp_computer", "emp_internet")
_RENAME = {
    **{column: metric for metric, column in KEY_INDICATORS.items()},
    "number_of_establishments": "establishments",
    "number_of_employees": "employees",
}
_VALUE_COLUMNS = ["establishments", "employees", *METRICS]


# --- preparation ---
def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    """Return the analysis view of the cleaned dataset (a copy).

    Raises:
        DataValidationError: Required columns are missing; years, flags or
            statuses are invalid; values are not numeric or are out of range;
            or records are duplicated.
    """
    needed = [
        *KEY_COLUMNS,
        "region_short",
        "geo_level",
        "is_leaf_industry",
        "data_status",
        "dq_flags",
        *COUNT_COLUMNS,
        *KEY_INDICATORS.values(),
    ]
    missing = find_missing_columns(df, needed)
    if missing:
        raise DataValidationError(f"Missing required columns: {missing}")
    if df.duplicated(list(KEY_COLUMNS)).any():
        raise DataValidationError(
            "Duplicate year/region/industry records found."
        )

    years = df["year"]
    if (
        not pd.api.types.is_numeric_dtype(years)
        or years.isna().any()
        or (years % 1 != 0).any()
    ):
        raise DataValidationError("Column 'year' must hold whole numbers.")
    if not pd.api.types.is_bool_dtype(df["is_leaf_industry"]):
        raise DataValidationError("Column 'is_leaf_industry' must be boolean.")
    if not df["data_status"].isin(DATA_STATUSES).all():
        raise DataValidationError(
            f"Column 'data_status' must be one of {list(DATA_STATUSES)}."
        )
    view = df.loc[df["data_status"] == "value", needed].copy()
    if view.empty:
        raise DataValidationError("No rows with data_status == 'value'.")
    for column in (*COUNT_COLUMNS, *KEY_INDICATORS.values()):
        try:
            view[column] = pd.to_numeric(view[column]).astype(float)
        except (ValueError, TypeError) as error:
            raise DataValidationError(
                f"Non-numeric value in '{column}': {error}"
            ) from error

    flagged = (
        view["dq_flags"].fillna("").astype(str).str.contains("pct_over_100")
    )
    view.loc[flagged, [KEY_INDICATORS[m] for m in _EMPLOYEE_METRICS]] = np.nan
    if (view[list(COUNT_COLUMNS)] < 0).any().any():
        raise DataValidationError("Negative counts found.")
    percents = view[list(KEY_INDICATORS.values())]
    if ((percents < 0) | (percents > 100)).any().any():
        raise DataValidationError("Unflagged percentages outside 0-100 found.")
    return view.rename(columns=_RENAME)


def _check_metric(metric: str) -> str:
    if metric not in METRICS:
        raise ValueError(
            f"Unknown metric '{metric}'. Choose one of {list(METRICS)}."
        )
    return metric


def _check_year(available: Iterable[int], year: int | None) -> int:
    """Return ``year`` (default: latest) after confirming it is available."""
    years = sorted(int(value) for value in set(available))
    if not years:
        raise DataValidationError(
            "No survey years available for this selection."
        )
    if year is None:
        return years[-1]
    if year not in years:
        raise ValueError(
            f"Year {year} is not available. Choose one of {years}."
        )
    return year


def national_series(df: pd.DataFrame) -> pd.DataFrame:
    """Return published national Information economy values by year."""
    view = prepare_data(df)
    rows = view[
        (view["region"] == NATIONAL_NAME)
        & (view["industry"] == TOTAL_INDUSTRY)
    ]
    if rows.empty:
        raise DataValidationError(
            "National Information economy rows are missing."
        )
    return rows.set_index("year")[_VALUE_COLUMNS].sort_index()


def group_data(
    df: pd.DataFrame,
    by: str = "region",
    include_nir: bool = False,
    include_ict_enabled: bool = False,
) -> pd.DataFrame:
    """Return one row per group and year for regions or industries.

    Args:
        by: ``"region"`` or ``"industry"``.
        include_nir: Include Negros Island Region (regions only).
        include_ict_enabled: Include ICT-enabled services (industries only).

    Returns:
        Columns ``name``, ``year``, ``establishments``, ``employees``, the four
        metrics and ``comparable`` (False for the 2015 regional-split values).
    """
    view = prepare_data(df)
    if by == "region":
        keep = (view["geo_level"] == "region") & (
            view["industry"] == TOTAL_INDUSTRY
        )
        if not include_nir:
            keep &= view["region_short"] != NEGROS
        rows = view[keep].assign(name=lambda t: t["region_short"])
        comparable = ~(
            (rows["year"] == 2015) & rows["name"].isin(NOT_COMPARABLE_2015)
        )
    elif by == "industry":
        keep = (view["region"] == NATIONAL_NAME) & view[
            "is_leaf_industry"
        ].astype(bool)
        if not include_ict_enabled:
            keep &= view["industry"] != ICT_ENABLED
        rows = view[keep].assign(name=lambda t: t["industry"])
        comparable = pd.Series(True, index=rows.index)
    else:
        raise ValueError("'by' must be 'region' or 'industry'.")
    rows = rows.assign(comparable=comparable)
    return rows[["name", "year", *_VALUE_COLUMNS, "comparable"]].reset_index(
        drop=True
    )


# --- rankings ---
def rank_groups(
    df: pd.DataFrame,
    by: str = "region",
    metric: str = "internet",
    year: int | None = None,
    min_base: int = MIN_BASE,
    **options: bool,
) -> pd.DataFrame:
    """Rank regions or industries on one metric in one year (1 = lowest).

    Args:
        options: ``include_nir`` or ``include_ict_enabled``
            (see :func:`group_data`).

    Returns:
        Columns ``name``, ``year``, ``establishments``, ``value``,
        ``comparable``, ``national``, ``gap_pp``, ``rankable`` and ``rank``,
        sorted from lowest value up.
        Tied values share a rank; unranked groups have a missing rank.
    """
    _check_metric(metric)
    data = group_data(df, by, **options)
    year = _check_year(data["year"], year)
    national = national_series(df)
    _check_year(national.index, year)
    columns = ["name", "year", "establishments", metric, "comparable"]
    table = data.loc[data["year"] == year, columns]
    table = table.rename(columns={metric: "value"})
    table["national"] = national.loc[year, metric]
    table["gap_pp"] = (table["value"] - table["national"]).round(1)
    table["rankable"] = table["establishments"] >= min_base
    table["rank"] = (
        table["value"]
        .where(table["rankable"])
        .rank(method="min")
        .astype("Int64")
    )
    return table.sort_values(["value", "name"]).reset_index(drop=True)


def _extreme_groups(
    df: pd.DataFrame,
    by: str,
    metric: str,
    year: int | None,
    n: int,
    highest: bool,
    min_base: int,
    **options: bool,
) -> pd.DataFrame:
    if n < 1:
        raise ValueError("'n' must be at least 1.")
    table = rank_groups(df, by, metric, year, min_base, **options)
    table = table[table["rankable"] & table["value"].notna()]
    pick = table.nlargest if highest else table.nsmallest
    return pick(n, "value", keep="all").reset_index(drop=True)


def rank_regions(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    min_base: int = MIN_BASE,
    include_nir: bool = False,
) -> pd.DataFrame:
    """Rank regions on a metric (1 = lowest). See :func:`rank_groups`."""
    return rank_groups(
        df, "region", metric, year, min_base, include_nir=include_nir
    )


def rank_industries(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    min_base: int = MIN_BASE,
    include_ict_enabled: bool = False,
) -> pd.DataFrame:
    """Rank industries on a metric (1 = lowest). See :func:`rank_groups`."""
    return rank_groups(
        df,
        "industry",
        metric,
        year,
        min_base,
        include_ict_enabled=include_ict_enabled,
    )


def computer_adoption_by_region(
    df: pd.DataFrame, year: int | None = None
) -> pd.DataFrame:
    """Share of establishments with computers, by region."""
    return rank_regions(df, "computers", year)


def internet_adoption_by_region(
    df: pd.DataFrame, year: int | None = None
) -> pd.DataFrame:
    """Share of establishments with internet access, by region."""
    return rank_regions(df, "internet", year)


def computer_adoption_by_industry(
    df: pd.DataFrame, year: int | None = None
) -> pd.DataFrame:
    """Share of establishments with computers, by industry (national)."""
    return rank_industries(df, "computers", year)


def internet_adoption_by_industry(
    df: pd.DataFrame, year: int | None = None
) -> pd.DataFrame:
    """Share of establishments with internet access, by industry (national)."""
    return rank_industries(df, "internet", year)


def highest_regions(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    n: int = 5,
    min_base: int = MIN_BASE,
) -> pd.DataFrame:
    """Return the ``n`` highest ranked regions; keep ties."""
    return _extreme_groups(df, "region", metric, year, n, True, min_base)


def lowest_regions(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    n: int = 5,
    min_base: int = MIN_BASE,
) -> pd.DataFrame:
    """Return the ``n`` lowest ranked regions; keep ties."""
    return _extreme_groups(df, "region", metric, year, n, False, min_base)


def highest_industries(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    n: int = 5,
    min_base: int = MIN_BASE,
) -> pd.DataFrame:
    """Return the ``n`` highest ranked industries; keep ties."""
    return _extreme_groups(df, "industry", metric, year, n, True, min_base)


def lowest_industries(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    n: int = 5,
    min_base: int = MIN_BASE,
) -> pd.DataFrame:
    """Return the ``n`` lowest ranked industries; keep ties."""
    return _extreme_groups(df, "industry", metric, year, n, False, min_base)


def _compare(table: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    if len(names) < 2:
        raise ValueError("Give at least two names to compare.")
    indexed = table.set_index("name")
    unknown = [name for name in names if name not in indexed.index]
    if unknown:
        raise ValueError(
            f"Unknown names: {unknown}. Available: {sorted(indexed.index)}"
        )
    columns = [
        "year",
        "establishments",
        "value",
        "gap_pp",
        "rankable",
        "comparable",
    ]
    result = indexed.loc[names, columns]
    result["difference_from_first_pp"] = (
        result["value"] - result["value"].iloc[0]
    ).round(1)
    return result


def compare_regions(
    df: pd.DataFrame,
    regions: list[str],
    metric: str = "internet",
    year: int | None = None,
) -> pd.DataFrame:
    """Compare named regions; differences are relative to the first one."""
    return _compare(rank_regions(df, metric, year, include_nir=True), regions)


def compare_industries(
    df: pd.DataFrame,
    industries: list[str],
    metric: str = "internet",
    year: int | None = None,
) -> pd.DataFrame:
    """Compare named industries; differences are relative to the first one."""
    return _compare(
        rank_industries(df, metric, year, include_ict_enabled=True), industries
    )


# --- KPI formulas ---
def percentage_point_change(start: float | pd.Series, end: float | pd.Series):
    """Absolute change between two percentages: ``end - start`` (in pp)."""
    return end - start


def relative_growth_pct(start: float | pd.Series, end: float | pd.Series):
    """Relative growth in percent: ``(end - start) / start * 100``.

    This is not a percentage-point change. It is missing where ``start`` is 0.
    """
    if np.any(np.asarray(start) < 0) or np.any(np.asarray(end) < 0):
        raise ValueError("Relative growth needs non-negative values.")
    change = end - start
    if isinstance(start, pd.Series):
        return change / start.where(start != 0) * 100
    return change / start * 100 if start != 0 else change * np.nan


def share_of_non_use_removed(start: float | pd.Series, end: float | pd.Series):
    """Phase 5 measure: ``(end - start) / (100 - start) * 100``.

    The share of the starting non-use that disappeared. Missing where ``start``
    is already 100.
    """
    for value in (start, end):
        array = np.asarray(value, dtype=float)
        if np.any((array < 0) | (array > 100)):
            raise ValueError("Values must be percentages between 0 and 100.")
    change = end - start
    room = 100 - start
    if isinstance(start, pd.Series):
        return change / room.where(room != 0) * 100
    return change / room * 100 if room != 0 else change * np.nan


def average_adoption(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    by: str = "region",
    weighted: bool = True,
    min_base: int = 0,
    **options: bool,
) -> dict[str, object]:
    """Average a metric across regions or industries.

    The approved headline figure is the published national value
    (:func:`national_series`). This average is a supplement.

    Args:
        weighted: Weight by establishments (breadth metrics) or employees
            (depth metrics). If False, every group counts equally.

    Returns:
        ``value``, ``year``, ``weighted``, ``groups_used`` and
        ``groups_excluded``
        (names left out for missing values or a base below ``min_base``).
    """
    _check_metric(metric)
    data = group_data(df, by, **options)
    year = _check_year(data["year"], year)
    data = data[data["year"] == year]
    weight = "employees" if metric in _EMPLOYEE_METRICS else "establishments"
    usable = data[metric].notna() & (data["establishments"] >= min_base)
    if weighted:
        usable &= data[weight] > 0
    used = data[usable]
    if used.empty:
        value = np.nan
    elif weighted:
        value = float(np.average(used[metric], weights=used[weight]))
    else:
        value = float(used[metric].mean())
    return {
        "value": value,
        "year": year,
        "weighted": weighted,
        "groups_used": len(used),
        "groups_excluded": data.loc[~usable, "name"].tolist(),
    }


def average_computer_adoption(
    df: pd.DataFrame,
    year: int | None = None,
    by: str = "region",
    weighted: bool = True,
) -> float:
    """Average share with computers. See :func:`average_adoption`."""
    return average_adoption(df, "computers", year, by, weighted)["value"]


def average_internet_adoption(
    df: pd.DataFrame,
    year: int | None = None,
    by: str = "region",
    weighted: bool = True,
) -> float:
    """Average share with internet. See :func:`average_adoption`."""
    return average_adoption(df, "internet", year, by, weighted)["value"]


def _extreme_rate(
    df: pd.DataFrame,
    metric: str,
    year: int | None,
    by: str,
    min_base: int,
    highest: bool,
) -> dict[str, object]:
    table = _extreme_groups(df, by, metric, year, 1, highest, min_base)
    if table.empty:
        raise DataValidationError(
            "No rankable group has a value for this selection."
        )
    return {
        "value": float(table["value"].iloc[0]),
        "groups": table["name"].tolist(),
        "year": int(table["year"].iloc[0]),
    }


def highest_adoption_rate(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    by: str = "region",
    min_base: int = MIN_BASE,
) -> dict[str, object]:
    """Highest rate among rankable groups, with every group that reaches it."""
    return _extreme_rate(df, metric, year, by, min_base, True)


def lowest_adoption_rate(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    by: str = "region",
    min_base: int = MIN_BASE,
) -> dict[str, object]:
    """Lowest rate among rankable groups, with every group that has it."""
    return _extreme_rate(df, metric, year, by, min_base, False)


def kpi_summary(df: pd.DataFrame, year: int | None = None) -> pd.DataFrame:
    """National KPIs for ``year`` compared with the first survey year.

    Returns:
        One row per metric: ``value``, ``start_year``, ``start_value``,
        ``change_pp``, ``relative_growth_pct`` and
        ``share_of_non_use_removed_pct``.
    """
    national = national_series(df)
    year = _check_year(national.index, year)
    first = int(national.index.min())
    start, end = (
        national.loc[first, list(METRICS)],
        national.loc[year, list(METRICS)],
    )
    return pd.DataFrame(
        {
            "value": end,
            "start_year": first,
            "start_value": start,
            "change_pp": percentage_point_change(start, end),
            "relative_growth_pct": relative_growth_pct(start, end),
            "share_of_non_use_removed_pct": share_of_non_use_removed(
                start, end
            ),
        }
    ).rename_axis("metric")


# --- trends ---
def national_trend(df: pd.DataFrame, metric: str = "internet") -> pd.DataFrame:
    """National values by survey round, with change from the previous round.

    Surveys are unevenly spaced, so these are round-to-round changes, not
    year-over-year changes; ``years_apart`` shows the interval.
    """
    _check_metric(metric)
    values = national_series(df)[metric]
    previous = values.shift()
    years = values.index.to_series()
    return pd.DataFrame(
        {
            "value": values,
            "years_apart": years.diff().astype("Int64"),
            "change_pp": percentage_point_change(previous, values),
            "relative_growth_pct": relative_growth_pct(previous, values),
        }
    )


def computer_adoption_trend(df: pd.DataFrame) -> pd.DataFrame:
    """National trend in establishments with computers."""
    return national_trend(df, "computers")


def internet_adoption_trend(df: pd.DataFrame) -> pd.DataFrame:
    """National trend in establishments with internet access."""
    return national_trend(df, "internet")


def _trends(
    df: pd.DataFrame,
    by: str,
    metric: str,
    names: list[str] | None,
    mask_not_comparable: bool,
    **options: bool,
) -> pd.DataFrame:
    _check_metric(metric)
    data = group_data(df, by, **options)
    if names is not None:
        unknown = sorted(set(names) - set(data["name"]))
        if unknown:
            raise ValueError(f"Unknown names: {unknown}")
        data = data[data["name"].isin(names)]
    if mask_not_comparable:
        data = data.assign(**{metric: data[metric].where(data["comparable"])})
    order = (
        list(names) if names is not None else data["name"].unique().tolist()
    )
    return data.pivot(index="name", columns="year", values=metric).reindex(
        order
    )


def regional_trends(
    df: pd.DataFrame,
    metric: str = "internet",
    regions: list[str] | None = None,
    include_nir: bool = False,
    mask_not_comparable: bool = False,
) -> pd.DataFrame:
    """Region x year table of a metric.

    Args:
        mask_not_comparable: Blank the 2015 values affected by the
            regional split.
    """
    return _trends(
        df,
        "region",
        metric,
        regions,
        mask_not_comparable,
        include_nir=include_nir,
    )


def industry_trends(
    df: pd.DataFrame,
    metric: str = "internet",
    industries: list[str] | None = None,
    include_ict_enabled: bool = False,
) -> pd.DataFrame:
    """Industry x year table of a metric (national rows)."""
    return _trends(
        df,
        "industry",
        metric,
        industries,
        False,
        include_ict_enabled=include_ict_enabled,
    )


def change_between_years(
    df: pd.DataFrame,
    metric: str = "internet",
    start: int = 2010,
    end: int = 2021,
    by: str = "region",
) -> pd.DataFrame:
    """Change in each group between two survey years.

    Groups missing either value keep missing results. Small bases are not
    removed here; the establishment counts are returned so they can be judged.
    ``comparable`` is False if either year is affected by the 2015 regional
    split.
    """
    _check_metric(metric)
    data = group_data(df, by)
    for year in (start, end):
        _check_year(data["year"], year)
    if start >= end:
        raise ValueError("'start' must be earlier than 'end'.")
    values = data.pivot(index="name", columns="year", values=metric)
    bases = data.pivot(index="name", columns="year", values="establishments")
    flags = data.pivot(index="name", columns="year", values="comparable")
    first, last = values[start], values[end]
    return pd.DataFrame(
        {
            "start_value": first,
            "end_value": last,
            "change_pp": percentage_point_change(first, last).round(1),
            "relative_growth_pct": relative_growth_pct(first, last),
            "share_of_non_use_removed_pct": share_of_non_use_removed(
                first, last
            ),
            "start_establishments": bases[start],
            "end_establishments": bases[end],
            "comparable": flags[start].eq(True) & flags[end].eq(True),
        }
    ).sort_values("change_pp")


# --- gaps ---
def gap_flags(
    df: pd.DataFrame,
    by: str = "region",
    min_base: int = MIN_BASE,
    lag_breadth_pp: float = LAG_BREADTH_PP,
    lag_depth_pp: float = LAG_DEPTH_PP,
) -> pd.DataFrame:
    """Gaps to national and lag flags for every group and year.

    A group lags on breadth if its internet gap is at most ``-lag_breadth_pp``,
    and on depth if its employee computer-with-internet gap is at most
    ``-lag_depth_pp``. Unranked groups are never flagged.
    """
    data = group_data(df, by)
    national = national_series(df)
    missing = sorted(set(data["year"]) - set(national.index))
    if missing:
        raise DataValidationError(f"No national values for years: {missing}")
    for metric in METRICS:
        data[f"gap_{metric}"] = (
            data[metric] - data["year"].map(national[metric])
        ).round(1)
    data["rankable"] = data["establishments"] >= min_base
    data["lag_breadth"] = data["rankable"] & (
        data["gap_internet"] <= -lag_breadth_pp
    )
    data["lag_depth"] = data["rankable"] & (
        data["gap_emp_internet"] <= -lag_depth_pp
    )
    return data


def _lag_label(row: pd.Series) -> str:
    if not row["rankable"]:
        return "not ranked (small group)"
    return {
        (True, True): "BOTH",
        (True, False): "breadth only",
        (False, True): "depth only",
        (False, False): "neither",
    }[(bool(row["lag_breadth"]), bool(row["lag_depth"]))]


def scorecard(
    df: pd.DataFrame,
    by: str = "region",
    year: int | None = None,
    **thresholds: float,
) -> pd.DataFrame:
    """Phase 5 scorecard for one year: values, gaps, ranks and lag labels.

    Args:
        thresholds: ``min_base``, ``lag_breadth_pp`` or ``lag_depth_pp``.
    """
    flags = gap_flags(df, by, **thresholds)
    year = _check_year(flags["year"], year)
    table = flags[flags["year"] == year].set_index("name")
    table["lags_on"] = table.apply(_lag_label, axis=1)
    for metric in ("internet", "emp_internet"):
        table[f"rank_{metric}"] = (
            table[metric]
            .where(table["rankable"])
            .rank(method="min")
            .astype("Int64")
        )
    columns = [
        "establishments",
        "internet",
        "gap_internet",
        "rank_internet",
        "emp_internet",
        "gap_emp_internet",
        "rank_emp_internet",
        "computers",
        "gap_computers",
        "lags_on",
    ]
    return table[columns].sort_values(["rank_internet", "rank_emp_internet"])


def lag_persistence(
    df: pd.DataFrame, by: str = "region", **thresholds: float
) -> pd.DataFrame:
    """Count the survey rounds in which each group was ranked and lagging."""
    grouped = gap_flags(df, by, **thresholds).groupby("name")
    return pd.DataFrame(
        {
            "rounds_ranked": grouped["rankable"].sum(),
            "rounds_lag_breadth": grouped["lag_breadth"].sum(),
            "rounds_lag_depth": grouped["lag_depth"].sum(),
        }
    ).sort_values(["rounds_lag_breadth", "rounds_lag_depth"], ascending=False)


def gap_change(
    df: pd.DataFrame,
    by: str = "region",
    start: int = 2010,
    end: int = 2021,
    early_rounds: tuple[int, ...] = EARLY_ROUNDS,
    late_rounds: tuple[int, ...] = LATE_ROUNDS,
    min_base: int = MIN_BASE,
    lag_breadth_pp: float = LAG_BREADTH_PP,
    lag_depth_pp: float = LAG_DEPTH_PP,
) -> pd.DataFrame:
    """Did each group's gap close? (Phase 5 change table.)

    ``status`` uses the ``start`` and ``end`` years. The ``*_avg`` columns
    repeat the comparison with the averages of ``early_rounds`` and
    ``late_rounds``.

    Returns:
        Indexed by ``(measure, name)``, where measure is ``internet`` or
        ``emp_internet``.
    """
    flags = gap_flags(df, by, min_base, lag_breadth_pp, lag_depth_pp)
    for year in (start, end):
        _check_year(flags["year"], year)
    rows = []
    for name, group in flags.groupby("name"):
        group = group.set_index("year")
        for metric, threshold in (
            ("internet", lag_breadth_pp),
            ("emp_internet", lag_depth_pp),
        ):
            gaps = group[f"gap_{metric}"]
            first, last = gaps.get(start, np.nan), gaps.get(end, np.nan)
            ranked = bool(
                group["rankable"].get(start, False)
                and group["rankable"].get(end, False)
            )
            early = gaps[
                group.index.isin(early_rounds) & group["rankable"]
            ].mean()
            late = gaps[
                group.index.isin(late_rounds) & group["rankable"]
            ].mean()
            if not ranked or pd.isna(first) or pd.isna(last):
                status = "not classified"
            elif first <= -threshold and last <= -threshold:
                status = "still lagging"
            elif first <= -threshold:
                status = "caught up"
            elif last <= -threshold:
                status = "fell behind"
            else:
                status = "not lagging at either end"
            rows.append(
                (
                    name,
                    metric,
                    group[metric].get(start, np.nan),
                    group[metric].get(end, np.nan),
                    first,
                    last,
                    last - first,
                    early,
                    late,
                    late - early,
                    status,
                )
            )
    columns = [
        "name",
        "measure",
        "start_value",
        "end_value",
        "gap_start",
        "gap_end",
        "gap_change",
        "gap_early_avg",
        "gap_late_avg",
        "gap_change_avg",
        "status",
    ]
    table = pd.DataFrame(rows, columns=columns).set_index(["measure", "name"])
    return table.sort_values(["measure", "gap_change"]).round(1)


def gap_summary_by_year(
    df: pd.DataFrame, by: str = "region", **thresholds: float
) -> pd.DataFrame:
    """Average distance from national and number of lagging groups, by year."""
    flags = gap_flags(df, by, **thresholds)
    grouped = flags[flags["rankable"]].groupby("year")
    return pd.DataFrame(
        {
            "groups_ranked": grouped.size(),
            "mean_abs_gap_internet": grouped["gap_internet"].apply(
                lambda s: s.abs().mean()
            ),
            "mean_abs_gap_emp_internet": grouped["gap_emp_internet"].apply(
                lambda s: s.abs().mean()
            ),
            "groups_lag_breadth": grouped["lag_breadth"].sum(),
            "groups_lag_depth": grouped["lag_depth"].sum(),
        }
    ).round(1)


def gap_spread_over_time(
    df: pd.DataFrame,
    metric: str = "internet",
    by: str = "region",
    min_base: int = 0,
    **options: bool,
) -> pd.DataFrame:
    """How far apart groups are in each year (Phase 4 spread table).

    The defaults count every group with a value. Phase 4 regional figures
    also include Negros Island Region (``include_nir=True``).
    """
    _check_metric(metric)
    data = group_data(df, by, **options)
    grouped = data[data["establishments"] >= min_base].groupby("year")[metric]
    table = pd.DataFrame(
        {
            "groups": grouped.count(),
            "min": grouped.min(),
            "q25": grouped.quantile(0.25),
            "median": grouped.median(),
            "q75": grouped.quantile(0.75),
            "max": grouped.max(),
            "std": grouped.std(),
        }
    )
    table["range_pp"] = table["max"] - table["min"]
    table["iqr_pp"] = table["q75"] - table["q25"]
    return table


def extreme_gap(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    by: str = "region",
    min_base: int = MIN_BASE,
) -> dict[str, object]:
    """Highest and lowest rankable groups and the distance between them."""
    high = highest_adoption_rate(df, metric, year, by, min_base)
    low = lowest_adoption_rate(df, metric, year, by, min_base)
    return {
        "year": high["year"],
        "highest": high,
        "lowest": low,
        "range_pp": round(high["value"] - low["value"], 1),
    }


def pairwise_gaps(
    df: pd.DataFrame,
    metric: str = "internet",
    year: int | None = None,
    by: str = "region",
    min_base: int = MIN_BASE,
) -> pd.DataFrame:
    """Matrix of differences in pp: row minus column (rankable groups)."""
    table = rank_groups(df, by, metric, year, min_base)
    values = table[table["rankable"]].set_index("name")["value"].dropna()
    matrix = values.to_numpy()[:, None] - values.to_numpy()[None, :]
    return pd.DataFrame(
        matrix, index=values.index, columns=values.index
    ).round(1)


def compare_computer_internet(
    df: pd.DataFrame, by: str = "region", year: int | None = None
) -> pd.DataFrame:
    """Computer minus internet use for each group, in percentage points."""
    data = group_data(df, by)
    year = _check_year(data["year"], year)
    table = data[data["year"] == year].set_index("name")[
        ["establishments", *METRICS]
    ]
    table["establishment_difference_pp"] = (
        table["computers"] - table["internet"]
    ).round(1)
    table["employee_difference_pp"] = (
        table["emp_computer"] - table["emp_internet"]
    ).round(1)
    return table.sort_values("establishment_difference_pp", ascending=False)


# --- Phase 5 analyses ---
def _region_industry_cells(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """Region x detailed-industry rows inside the Information economy."""
    view = prepare_data(df)
    keep = (
        (view["geo_level"] == "region")
        & view["is_leaf_industry"].astype(bool)
        & (view["industry"] != ICT_ENABLED)
        & (view["year"] == year)
    )
    return view[keep]


def industry_mix_test(
    df: pd.DataFrame,
    year: int | None = None,
    coverage_min: float = COVERAGE_MIN,
) -> pd.DataFrame:
    """Compare each region's employee use with what its industry mix predicts.

    Measure: employees using a computer with internet. ``expected_from_mix``
    applies national industry rates to the region's employees;
    ``expected_ex_ncr`` applies rates for the country outside NCR. Only regions
    whose industry rows cover ``coverage_min`` % of employees are ``testable``.
    An expected value is missing if a benchmark rate it needs is undefined
    (for example, an industry employing nobody outside NCR).
    """
    regions = group_data(df, "region")
    year = _check_year(regions["year"], year)
    industries = group_data(df, "industry")
    national_rows = industries[industries["year"] == year].set_index("name")
    cells = _region_industry_cells(df, year)
    ncr = cells[cells["region_short"] == NCR].set_index("industry")
    ncr = ncr.reindex(national_rows.index)
    ncr_employees = ncr["employees"].fillna(0)
    outside = national_rows["employees"] - ncr_employees
    rate = national_rows["emp_internet"]
    rate_outside = (
        (
            national_rows["employees"] * rate
            - ncr_employees * ncr["emp_internet"].fillna(0)
        )
        / outside.where(outside > 0)
    ).clip(0, 100)
    cells = cells.dropna(subset=["employees", "emp_internet"])
    cells = cells[cells["industry"].isin(rate.dropna().index)]
    national_value = national_series(df).loc[year, "emp_internet"]

    rows = []
    for _, region in regions[regions["year"] == year].iterrows():
        own = cells[cells["region_short"] == region["name"]]
        covered = own["employees"].sum()

        def weighted(values: pd.Series) -> float:
            if not covered or values[own["employees"] > 0].isna().any():
                return np.nan
            return (own["employees"] * values).sum() / covered

        observed = weighted(own["emp_internet"])
        expected = weighted(own["industry"].map(rate))
        expected_outside = weighted(own["industry"].map(rate_outside))
        manufacturing = own.loc[
            own["industry"] == ICT_MANUFACTURING, "employees"
        ].sum()
        rows.append(
            (
                region["name"],
                covered / region["employees"] * 100,
                manufacturing / region["employees"] * 100,
                region["emp_internet"],
                observed,
                expected,
                observed - expected,
                expected - national_value,
                expected_outside,
                observed - expected_outside,
            )
        )
    columns = [
        "region",
        "coverage_pct",
        "ict_mfg_emp_share_pct",
        "published",
        "observed_covered",
        "expected_from_mix",
        "observed_minus_expected",
        "mix_effect_vs_national",
        "expected_ex_ncr",
        "observed_minus_expected_ex_ncr",
    ]
    table = pd.DataFrame(rows, columns=columns).set_index("region")
    table["testable"] = table["coverage_pct"] >= coverage_min
    return table.round(1)


def decompose_national_change(
    df: pd.DataFrame, start: int, end: int, metric: str = "emp_internet"
) -> tuple[dict[str, float], pd.DataFrame]:
    """Split a national employee-share change into within and mix parts.

    For each industry: ``within = (r1 - r0) * (s0 + s1) / 2`` and
    ``mix = (s1 - s0) * ((r0 + r1) / 2 - R0)``, where ``s`` is the employee
    share, ``r`` the industry rate and ``R0`` the starting overall rate.
    This is an accounting split, not a causal explanation.

    Returns:
        ``(summary, detail_by_industry)``.
    """
    if metric not in _EMPLOYEE_METRICS:
        raise ValueError(
            f"The split applies to employee metrics: {_EMPLOYEE_METRICS}"
        )
    industries = group_data(df, "industry")
    for year in (start, end):
        _check_year(industries["year"], year)
    if start >= end:
        raise ValueError("'start' must be earlier than 'end'.")
    wide = (
        industries[industries["year"].isin([start, end])]
        .pivot(index="name", columns="year", values=["employees", metric])
        .dropna()
    )
    if wide.empty:
        raise DataValidationError(
            "No industry has complete data for both years."
        )
    employees, rates = wide["employees"], wide[metric]
    share_start = employees[start] / employees[start].sum()
    share_end = employees[end] / employees[end].sum()
    overall = (share_start * rates[start]).sum()
    within = (rates[end] - rates[start]) * (share_start + share_end) / 2
    mix = (share_end - share_start) * (
        (rates[start] + rates[end]) / 2 - overall
    )
    detail = pd.DataFrame(
        {
            "emp_share_start": share_start * 100,
            "emp_share_end": share_end * 100,
            "rate_start": rates[start],
            "rate_end": rates[end],
            "within_pp": within,
            "mix_pp": mix,
            "total_pp": within + mix,
        }
    ).sort_values("total_pp")
    national = national_series(df)
    summary = {
        "published_change": national.loc[end, metric]
        - national.loc[start, metric],
        "rebuilt_change": detail["total_pp"].sum(),
        "within_industry": within.sum(),
        "industry_mix": mix.sum(),
        "coverage_start_pct": employees[start].sum()
        / national.loc[start, "employees"]
        * 100,
        "coverage_end_pct": employees[end].sum()
        / national.loc[end, "employees"]
        * 100,
    }
    return {key: float(value) for key, value in summary.items()}, detail


def priority_cells(
    df: pd.DataFrame,
    year: int | None = None,
    min_base: int = MIN_BASE,
    lag_pp: float = LAG_BREADTH_PP,
) -> pd.DataFrame:
    """Region x industry groups behind their industry on internet access.

    ``est_without_internet`` is an estimate:
    ``establishments * (100 - internet %) / 100``, rounded.
    """
    industries = group_data(df, "industry")
    year = _check_year(industries["year"], year)
    national_rate = industries[industries["year"] == year].set_index("name")[
        "internet"
    ]
    cells = _region_industry_cells(df, year)
    cells = (
        cells[cells["establishments"] >= min_base]
        .dropna(subset=["internet"])
        .copy()
    )
    cells["gap_vs_same_industry"] = (
        cells["internet"] - cells["industry"].map(national_rate)
    ).round(1)
    cells["est_without_internet"] = (
        (cells["establishments"] * (100 - cells["internet"]) / 100)
        .round()
        .astype(int)
    )
    cells = cells[cells["gap_vs_same_industry"] <= -lag_pp]
    cells = cells.sort_values(
        ["est_without_internet", "gap_vs_same_industry"],
        ascending=[False, True],
    )
    columns = [
        "region_short",
        "industry",
        "establishments",
        "internet",
        "gap_vs_same_industry",
        "est_without_internet",
    ]
    return (
        cells[columns]
        .rename(columns={"region_short": "region"})
        .reset_index(drop=True)
    )
