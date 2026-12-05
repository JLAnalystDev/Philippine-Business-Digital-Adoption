# Phase 1 - Dataset Inspection & Cleaning Report

**Source file:** `data/raw/psa_dataset.csv` (PSA OpenSTAT export)
**Table title (line 1 of file):** Summary of Core ICT Indicators for Establishments Under Information Economy: Philippines by Geolocation, Industry Description, Data Items and Year
**SHA-256 of raw file (before and after processing):** `c26534fd0da09a12c533b7e8f1bcdf5eac948e5380d785e524298e79cc7708bd` - unchanged

## 1. What the raw file looks like
- Semicolon-delimited, CRLF line endings, 2 header-ish lines (title, blank) before the real header on line 3.
- 285 data rows x 188 columns: `Geolocation`, `Industry Description`, then 186 value columns = **31 indicators x 6 years** (2010, 2013, 2015, 2017, 2019, 2021).
- Wide format (year is baked into each column name). Hierarchy is encoded with leading dots (`..`, `....`, `......`) in both label columns.
- Every value cell is either a number, `..`, or `s`. No blanks, no thousands separators, no stray whitespace.
- 19 geolocation labels (1 national + 17 regions + Negros Island Region) x 15 industry labels = 285 rows (complete grid).

## 2. Transformations applied (all documented, none destructive)
| # | Transformation | Why |
|---|---|---|
| T1 | Skipped the title line and blank line; read all cells as text first | Header is on line 3; avoids silent type coercion |
| T2 | Reshaped wide -> tidy: one row per region x industry x year (1710 rows); the 31 indicators become columns | Year was embedded in column names; tidy form is needed for every later phase |
| T3 | Stripped leading dots from labels; kept originals in `geo_raw` / `industry_raw` | Dots encode hierarchy, not names |
| T4 | Added `industry_level`, `industry_parent`, `is_leaf_industry`, `geo_level`, `is_national_total` | Makes the hierarchy explicit so later phases can avoid double counting |
| T5 | Added `region_short` (documented mapping in the script) | Readable chart labels |
| T6 | `..` -> blank, `s` -> blank (never 0); row-level `data_status` records which marker it was | Keeps missing distinct from true zero |
| T7 | Renamed 31 indicator columns to snake_case; `number_of_*` = counts, `pct_*` = percentages | See `data_dictionary.csv` |
| T8 | Added `dq_flags` (informational flags only) | Surface problems without altering data |
| T9 | Added `source_line` | Every cleaned row traces back to a raw-file line |

**Not done on purpose:** no values were imputed, capped, rounded, interpolated or deleted; no rows were dropped; no years were added.

## 3. Validation
- Round-trip check: all 53,010 raw cells (285 x 186) were compared with the cleaned file - every numeric cell matches exactly and every `..`/`s` cell is blank.
- Row count: 285 raw rows x 6 years = 1710 cleaned rows (matches).
- Raw file hash identical before and after.

## 4. Missing-value report (full detail in `missing_value_report.csv`)
Of 53,010 indicator cells: **26,514 have values (50.0%)**, 6,687 are `s` (12.6%), 19,809 are `..` (37.4%).

Region x industry x year records by status (based on *Number of establishments*):

| year | value | suppressed | not_available |
|---|---|---|---|
| 2010 | 199 | 1 | 85 |
| 2013 | 149 | 49 | 87 |
| 2015 | 156 | 56 | 73 |
| 2017 | 142 | 56 | 87 |
| 2019 | 178 | 32 | 75 |
| 2021 | 168 | 55 | 62 |

Findings:
- Apart from the not-collected indicator-years below and 10 exception cells, a record (region x industry x year) is **entirely** value, entirely `s`, or entirely `..` - markers are essentially row-level, so `data_status` is stored per record.
- Some indicators were simply not collected in some years (all cells `..`):
- `pct_estab_social_media`: not collected in 2010, 2013, 2015
- `pct_estab_use_customer_service`: not collected in 2010, 2013, 2015, 2017
- `pct_estab_use_email`: not collected in 2010, 2013, 2015
- `pct_estab_use_im_bulletin`: not collected in 2010, 2013, 2015, 2017
- `pct_estab_use_internet_banking`: not collected in 2010, 2013, 2015, 2017
- `pct_estab_use_online_delivery`: not collected in 2010, 2013, 2015, 2017
- `pct_estab_use_voip_video`: not collected in 2010, 2013, 2015, 2017
- Cells whose marker differs from their row's marker (excluding the not-collected cases above): Region VIII (Eastern Visayas) / Publishing activities / 2013: 10 cells are `..` although the record's establishment count is `s` (both are blank in the cleaned file; the distinction is documented here).
- `..` and `s` are **not defined anywhere in the file**. I treat `..` as "not available / not reported" and `s` as "suppressed". **This is an assumption** - please confirm against the footnotes on the OpenSTAT table page.
- Real zeros exist and were kept (computers 3, internet 7, employees-computer 4, employees-internet 8); all sit on tiny bases (1-2 establishments).

## 5. Duplicate-record report
| check | count |
|---|---|
| full duplicate rows (raw wide) | 0 |
| duplicate (Geolocation, Industry) keys (raw) | 0 |
| duplicate column names (raw) | 0 |
| duplicate (region, industry, year) keys (cleaned) | 0 |
| labels that collide after stripping dots | 0 |

Records with identical values across all indicators within a year: 35 pairs, of which 0 are unexplained by hierarchy or national=single-region equality. All are explained by (a) an industry whose only reporting sub-industry equals it (parent/ancestor and descendant in the same region) or (b) a national row equal to the single region that reports it (e.g. Software publishing 2013 and 2019: Philippines = NCR). They are legitimate, not duplicates.

## 6. Data-quality findings
| Flag | Records | Meaning |
|---|---|---|
| `pct_over_100` | 4 | Employee shares above 100% (impossible for a share) |
| `small_base_lt10` | 201 | Fewer than 10 establishments - percentages jump in 10-100 point steps; informational only, threshold is my heuristic |
| `negros_region_split_2015` | 45 | All 15 industry rows of Western Visayas, Central Visayas and Negros Island Region in 2015 - not comparable with other years |
| `hierarchy_sum_mismatch` | 13 | Parent establishments differ from sum of children by 1 (rounding / disclosure control in source) |
| `region_sum_mismatch` | 1 | National Information economy differs from sum of regions by 1 |

**Values above 100%** (all in Region XI, 2019; computer and computer+internet values are identical in each):

| region_short | industry | year | pct_emp_using_computer | pct_emp_using_computer_internet |
|---|---|---|---|---|
| Davao Region | ICT service industries | 2019 | 105.9 | 105.9 |
| Davao Region | Telecommunication services | 2019 | 107.6 | 107.6 |
| Davao Region | Computer programming, consultancy & related activities | 2019 | 111.5 | 111.5 |
| Davao Region | Publishing activities | 2019 | 100.5 | 100.5 |

These are kept exactly as published. They do not affect the establishment-based computer/internet indicators. **Decision needed from you** - see section 9.

**Negros Island Region** has values only in 2015. In 2015 the regional totals add up to the national total only when Negros Island Region is counted separately, and Western Visayas drops (227 in 2013 -> 106 in 2015 -> 166 in 2017) while Negros Island Region has 94, which is consistent with the Negros provinces being reported as a separate region in 2015 (my inference; the file does not say so). Treat 2015 figures for those three regions as not comparable with other years.

**Hierarchy mismatches (off by 1):**

| region | industry | year | parent_value | sum_of_children | difference |
|---|---|---|---|---|---|
| MIMAROPA | Information economy | 2021 | 48 | 49 | -1 |
| NCR | Content and media sector | 2019 | 354 | 355 | -1 |
| Ilocos Region | Information economy | 2021 | 109 | 108 | 1 |
| Central Luzon | Content and media sector | 2019 | 44 | 45 | -1 |
| CALABARZON | Content and media sector | 2019 | 51 | 52 | -1 |
| CALABARZON | Information economy | 2021 | 440 | 439 | 1 |
| Bicol Region | Information economy | 2019 | 204 | 205 | -1 |
| Western Visayas | Information economy | 2021 | 153 | 154 | -1 |
| Central Visayas | Information economy | 2019 | 537 | 536 | 1 |
| Davao Region | Content and media sector | 2019 | 42 | 43 | -1 |
| SOCCSKSARGEN | Information economy | 2019 | 162 | 161 | 1 |
| Caraga | Information economy | 2021 | 60 | 59 | 1 |
| Philippines | ICT service industries | 2019 | 3547 | 3548 | -1 |

Information economy, national vs sum of regions:

| year | national_value | sum_of_regions | regions_without_value | difference |
|---|---|---|---|---|
| 2010 | 2379 | 2379 | 1 | 0 |
| 2013 | 4251 | 4251 | 1 | 0 |
| 2015 | 3786 | 3786 | 0 | 0 |
| 2017 | 3648 | 3648 | 1 | 0 |
| 2019 | 5542 | 5543 | 1 | -1 |
| 2021 | 3678 | 3678 | 1 | 0 |

## 7. Coverage
- Years: 2010, 2013, 2015, 2017, 2019, 2021 - six survey rounds with uneven gaps (3, 2, 2, 2, 2 years). No annual series; nothing was interpolated.
- *Information and Communication Technology-Enabled Services* has values **only in 2021** (national: 1,299 establishments). It is a separate top-level category, not a child of Information economy, and I cannot tell from the file whether it overlaps with the other industries.
- *Information economy* totals: the 17 standard regions each have an Information economy value in all 6 years; Negros Island Region has a value in 1 year (2015 only).
- National (Philippines) rows have values for all 14 core industries in all six years (ICT-Enabled Services adds a 15th in 2021).

## 8. Does the dataset support the research question?
"Which regions and industries lag in computer and internet use, and how has the gap changed over time?"

| Part of the question | Supported? | Notes |
|---|---|---|
| Regions | **Yes, with caveats** | Use *Information economy* rows per region. Some regions have gaps; 2015 boundaries differ |
| Industries | **Only partly** | The file contains only sub-industries of the *Information economy* (ICT and content/media), not the whole economy. "Lagging industries" can only be answered within this sector |
| Computer and internet use | **Yes** | Establishment-based shares are available for all years. National share is already 97.5% (computers) / 92.1% (internet) in 2010 and 99.7% / 98.7% in 2021 - a **ceiling effect** leaves little room for gaps. Employee-based and other indicators will show more variation |
| Gap over time | **Yes, with caveats** | Six uneven years; changing sample sizes; small bases |

## 9. Assumptions and open questions for you
1. `..` = not available, `s` = suppressed (not stated in file; please verify).
2. `pct_*` columns are shares of establishments (or of employees for the two employee columns). The file does not label this; it is inferred from the 0-100 range and from single-establishment rows showing only 0 or 100.
3. Values above 100% in Region XI 2019 are retained and flagged. Options: (a) keep and exclude from employee-based analysis, (b) set to missing in analysis only, (c) your call. Default if you don't decide: (a).
4. Because the data only cover the Information economy, do you want to keep the research question as is (and state the limitation) or reword it to "within the information economy"?
5. Number of establishments swings a lot between years (e.g. 5,542 in 2019 to 3,678 in 2021), which looks more like coverage than real change; I cannot confirm without PSA methodology notes, so I recommend not reading counts as business growth.
6. Percentages must not be averaged across regions or industries without weighting by establishments (or employees), and rows at different hierarchy levels must not be summed together.
