# Philippine Business Digital Adoption Analysis (2010–2021)

An end-to-end data analyst project built on official Philippine Statistics Authority (PSA) survey data. It looks at which regions and industries lag in computer and internet use among businesses, and how that gap changed between 2010 and 2021.

**Scope:** the data covers establishments in the **information economy only** (ICT and content/media industries). It has no figures for retail, agriculture or other sectors, so every result below is about this sector, not the whole Philippine economy.

---

## 📊 Live Dashboard

> [!IMPORTANT]
> **To open the dashboard:** copy the link below and paste it into Chrome.

```
https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/dashboard/
```

Or click here: [Open the Digital Adoption Dashboard](https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/dashboard/)

You can also download the repository and double-click `dashboard/index.html`. It works offline.

The goal was to answer a research question with defensible evidence, not to rank regions for the sake of it. Every finding is a **description of survey figures, not proof of cause**, and the project says so wherever it matters.

![Regional gaps in internet access narrowed sharply; gaps in employee use barely changed](Visualizations/Charts/20_headline_gap_change.png)

---

## Table of contents

- [Live dashboard](#-live-dashboard)

1. [Project overview](#project-overview)
2. [Research question](#research-question)
3. [Objectives](#objectives)
4. [Dataset source and description](#dataset-source-and-description)
5. [Technology stack](#technology-stack)
6. [Project structure](#project-structure)
7. [Methodology](#methodology)
8. [Dashboard preview](#dashboard-preview)
9. [Key findings](#key-findings)
10. [How to run the project](#how-to-run-the-project)
11. [Limitations](#limitations)
12. [Data attribution](#data-attribution)

---

## Project overview

The project takes a raw PSA table through cleaning, exploration, analysis, SQL, reusable Python code, an interactive dashboard and written reports. Each stage is kept in its own folder, and the numbers in the reports, SQL results, Python modules and dashboard were checked against each other.

## Research question

> **Which regions and industries lag in computer and internet use, and how has the gap changed over time?**

## Objectives

- Inspect and clean the PSA dataset without losing or inventing any value.
- Describe computer and internet use by region, industry and survey year.
- Identify which regions and industries lag, using clear and adjustable rules.
- Measure whether the gaps widened or narrowed between 2010 and 2021.
- Reproduce the main results independently in SQL and in reusable Python code.
- Present the results in an offline interactive dashboard and written reports, with their limits stated.

## Dataset source and description

| Item | Detail |
|---|---|
| Publisher | Philippine Statistics Authority (PSA), [OpenSTAT](https://openstat.psa.gov.ph) |
| Topic | Information Society Use |
| Table | *Summary of Core ICT Indicators for Establishments Under Information Economy: Philippines by Geolocation, Industry Description, Data Items and Year* |
| Survey years | 2010, 2013, 2015, 2017, 2019, 2021 (unevenly spaced) |
| Raw file | `data/raw/psa_dataset.csv`: 285 rows × 188 columns, semicolon-delimited, wide format (31 indicators × 6 years) |
| Geography | Philippines (national), 17 regions, and Negros Island Region (2015 only) |
| Industries | 15 labels in a hierarchy: Information economy, ICT sector, Content and media sector, and their sub-industries. *ICT-enabled services* appears in 2021 only |
| Cleaned file | `data/processed/cleaned_dataset.csv`: 1,710 rows × 45 columns, one row per region × industry × year |

**Two kinds of measure are used throughout:**

| Term | Meaning |
|---|---|
| Internet access (breadth) | Share of **establishments** with internet access |
| Employee use (depth) | Share of **employees** routinely using a computer with internet |

Computer ownership is also analysed. All 31 indicators are described in `data/processed/data_dictionary.csv`.

> **Assumptions about the data file.** The file does not define the markers `..` and `s`. This project reads `..` as "not available" and `s` as "suppressed", and reads the `pct_*` columns as shares of establishments (or of employees for the two employee columns). Please confirm these against the footnotes on the OpenSTAT table page.

## Technology stack

| Area | Tools |
|---|---|
| Analysis and code | Python 3, pandas, NumPy |
| Charts in notebooks | Matplotlib, Seaborn |
| Notebooks | Jupyter Notebook / JupyterLab |
| Database | SQL (SQLite, built with Python's standard library) |
| Dashboard | HTML, CSS and JavaScript in one self-contained file; charts are drawn as inline SVG; no external libraries or internet connection needed |

## Project structure

```
philippine-business-digital-adoption/
├── README.md
├── requirements.txt
├── .gitignore
│
├── data/
│   ├── raw/
│   │   └── psa_dataset.csv                  original PSA download, never edited
│   ├── processed/
│   │   ├── cleaned_dataset.csv              approved cleaned dataset (used by everything else)
│   │   ├── data_dictionary.csv              meaning and unit of every column
│   │   ├── missing_value_report.csv         missing and suppressed values by indicator, region, industry, year
│   │   ├── data_quality_flags.csv           records flagged during cleaning
│   │   ├── phase1_cleaning_report.md        what was found and changed during cleaning
│   │   └── phase1_cleaning_script.py        reproduces the cleaned dataset from the raw file
│   └── external/                            empty, reserved for outside data
│
├── notebooks/
│   ├── 01_data_exploration.ipynb            structure, coverage, distributions, limitations
│   ├── 02_data_cleaning.ipynb               the cleaning steps, verified against the cleaned file
│   ├── 03_exploratory_data_analysis.ipynb   regions, industries, trends, spread (charts 01–14)
│   └── 04_business_analysis.ipynb           KPIs, who lags, gap change, industry mix (charts 15–19)
│
├── sql/
│   ├── 01_schema.sql                        table, adjustable thresholds and analysis views
│   ├── 02_data_quality_checks.sql           9 pass/fail checks on the data
│   ├── 03_analysis_queries.sql              9 business queries
│   ├── run_sql.py                           builds the SQLite database and saves each result
│   └── results/                             one CSV per query
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py                       load, validate and describe the dataset
│   └── analysis.py                          rankings, KPIs, trends, gaps and the Phase 5 analyses
│
├── visualizations/
│   ├── make_headline_chart.py               redraws the chart at the top of this README
│   └── charts/                              20 exported PNG charts
│
├── dashboard/
│   ├── index.html                           interactive dashboard (open in a browser)
│   ├── preview_overview.png                 screenshots used in this README
│   └── preview_regions.png
│
└── reports/
    ├── final_report.md                      findings, method, sensitivity checks, limitations
    └── recommendations.md                   seven evidence-based recommendations
```

`data/processed/` also holds the cleaning script and its documentation because the cleaning step produces them. `data/processed/ict_adoption.db` is created when you run the SQL step and is not tracked by git.

## Methodology

1. **Inspect and clean.** The raw table was read as text, reshaped from wide to tidy form, and its hierarchical labels turned into explicit columns. `..` and `s` became blanks, never zeros. No record was deleted, imputed, capped or rounded, and every one of the 53,010 raw values was traced to the cleaned file. Details are in [`data/processed/phase1_cleaning_report.md`](data/processed/phase1_cleaning_report.md) and `notebooks/02_data_cleaning.ipynb`.
2. **Explore.** Coverage, missing values, group sizes and distributions were examined before any conclusion was drawn (`notebooks/01_…`, `03_…`).
3. **Analyse.** Regions are measured by their overall *information economy* total, industries by the national rows of the detailed industries. The analysis rules below are analyst choices, set as parameters at the top of `notebooks/04_business_analysis.ipynb`, in `sql/01_schema.sql` and in `src/analysis.py`:

   | Rule | Value |
   |---|---|
   | Gap | Group value minus the national information economy value in the same year (percentage points) |
   | Lags | At least 2 points below national on internet access, or at least 10 points below on employee use |
   | Ranked | Only groups with at least 10 establishments |
   | Values above 100% | Four Davao Region employee values (2019) are excluded from analysis only; the cleaned file keeps them, flagged |
   | 2015 | Values for Western Visayas, Central Visayas and Negros Island Region are marked as not comparable |

   Other methods used: industry-mix comparison (observed employee use against what a region's industries would predict) and a split of the national change into "within-industry" and "industry-mix" parts.
4. **Cross-check.** The same results were calculated three ways: in the notebook, in SQL and in `src/`. They agree (see [How to run](#how-to-run-the-project)).
5. **Report.** Findings, sensitivity to other thresholds, and limitations are in `reports/`.

## Dashboard preview

Open [`dashboard/index.html`](https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/dashboard/) in a browser. It works offline and has five tabs: Overview, Regions, Industries, Gaps, and Context & limits, with a choice of measure and year on the regional and industry views.

![Dashboard overview](Visualizations/Charts/preview_overview.png)

![Dashboard regions tab](Visualizations/Charts/preview_regions.png)

The numbers are built into the page. If the data or calculations change, the dashboard does not update by itself.

## Key findings

*Information economy only. Full detail, tables and charts are in [`reports/final_report.md`](reports/final_report.md).*

**National picture**

| Measure (%) | 2010 | 2021 | Change (points) |
|---|---:|---:|---:|
| Establishments with computers | 97.5 | 99.7 | +2.2 |
| Establishments with internet access | 92.1 | 98.7 | +6.6 |
| Employees using a computer | 48.5 | 57.9 | +9.4 |
| Employees using a computer with internet | 31.3 | 53.3 | +22.0 |

**Who lags in 2021**

| | Internet access (establishments) | Employee use (computer with internet) |
|---|---|---|
| **Regions** | ARMM, Davao Region, Central Visayas, SOCCSKSARGEN, CAR | CALABARZON, Central Luzon, Central Visayas, MIMAROPA, SOCCSKSARGEN, Cagayan Valley |
| **Industries** | Computer and equipment repair (93.5%) | ICT manufacturing (30.2%) |

**How the gap changed (2010 → 2021)**

- The **internet access gap narrowed sharply**: regions' average distance from the national figure fell from 7.1 to 1.8 points.
- The **employee use gap barely changed**: from 15.6 to 15.1 points.
- **Central Visayas** lags on both measures and is below what its industry mix predicts, so it is the strongest case for follow-up.
- Part of the **fall in employee use between 2019 and 2021** (−6.0 points) is explained by industry mix: ICT manufacturing, a low-use industry, grew from 41.5% to 56.6% of employees while its own rate barely changed. The data does not say why.
- About 48 information economy establishments still lacked internet access in 2021, roughly 31 of them in computer and equipment repair.

![Change in each region's gap, 2010 to 2021](https://github.com/JLAnalystDev/Philippine-Business-Digital-Adoption/blob/main/Visualizations/Charts/06_industry_establishments_2021.png)

These are descriptive results. They show where gaps are, not why they exist.

## How to run the project

**Requirements:** Python 3.11 or newer (tested on Python 3.12). The libraries are listed in [`requirements.txt`](requirements.txt).

```bash
# 1. Create an environment and install the libraries
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install jupyterlab             # only needed to open the notebooks
```

All commands below are run from the project folder.

```bash
# 2. (Optional) rebuild the cleaned dataset from the raw file
python data/processed/phase1_cleaning_script.py

# 3. Build the SQLite database and run the SQL checks and queries (standard library only)
python sql/run_sql.py              # creates data/processed/ict_adoption.db and refreshes sql/results/*.csv

# 4. Use the reusable Python modules
python - <<'EOF'
from src import data_loader, analysis
df = data_loader.load_dataset(validate=True)
print(analysis.kpi_summary(df, 2021).round(1))
print(analysis.lowest_regions(df, "internet", 2021, n=3).round(1))
EOF

# 5. Open the notebooks (run 01 to 04 in order, from the notebooks/ folder)
jupyter lab notebooks/
```

**Dashboard:** double-click `dashboard/index.html`.

**Notes**

- Every notebook reads only files in `data/` (notebook 02 also reads the raw file and the Phase 1 report). Notebooks 03 and 04 write their charts to `visualizations/charts/`.
- The notebook outputs saved in this repository were produced without Jupyter in the build environment. Use **Restart & Run All** once to refresh them on your own machine.
- `python visualizations/make_headline_chart.py` redraws the headline chart at the top of this README (chart 20) from the project data.
- Steps 2 and 3 are deterministic: they reproduce the files stored in this repository.

**What was tested.** On a fresh copy of the project (Python 3.12, pandas 3.0.6): the cleaning script reproduces `cleaned_dataset.csv` exactly; the SQL step passes all 9 data checks and regenerates all 13 result files identically; the `src/` modules load and validate the data; all four notebooks run without errors; and the dashboard opens in Chromium with no errors and makes no internet requests. Other Python or library versions, and other browsers, were not tested.

## Limitations

- **Information economy only.** Conclusions cannot be extended to other sectors or the whole economy.
- **Six unevenly spaced survey rounds**, the latest from 2021. Changes are between survey rounds, not year over year.
- **Ceiling effect.** Nearly all establishments report computers and internet, so gaps in breadth are small. Employee use shows more variation.
- **No margins of error** in the source, so no difference is tested for statistical significance.
- **Small groups are volatile** (for example ARMM has 11 establishments in 2021), and establishment counts swing between rounds, which may reflect survey coverage rather than real change.
- **2015** regional values for Western Visayas, Central Visayas and Negros Island Region are not comparable because of the Negros Island Region split.
- **Industry employee totals** differ from the national total by one employee in 2019 and 2021.
- **Assumptions and analyst choices:** the meaning of `..` and `s`, the percentage bases, the 2-point and 10-point lag thresholds and the 10-establishment minimum. The report shows how the regional lists change under other thresholds.
- **Descriptive only.** No result shows cause, and no forecast is made.
- **Static dashboard.** Its numbers do not refresh automatically.

## Data attribution

Source data: **Philippine Statistics Authority (PSA)**, OpenSTAT, *Core ICT Indicators for Establishments* (Information Society Use), survey years 2010–2021. The data belongs to the PSA. This project is an independent analysis and is not endorsed by or affiliated with the PSA. Check the PSA and OpenSTAT terms of use before redistributing the data.
