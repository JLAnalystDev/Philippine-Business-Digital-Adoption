# Philippine Business Digital Adoption Analysis (2010–2021)

An end-to-end data analyst project built on official Philippine Statistics Authority (PSA) survey data. It looks at which regions and industries lag in computer and internet use among businesses, and how that gap changed between 2010 and 2021.

**Scope:** the data covers establishments in the **information economy only** (ICT and content/media industries). It has no figures for retail, agriculture or other sectors, so every result below is about this sector, not the whole Philippine economy.

---

## 📊 Live Dashboard

[**Open the Digital Adoption Dashboard**](https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/Dashboard/Dashboard%20.html)

```
https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/Dashboard/Dashboard%20.html
```

You can also [get the file from GitHub](https://github.com/JLAnalystDev/Philippine-Business-Digital-Adoption/blob/main/Dashboard/Dashboard%20.html) with **Download raw file** and open it in a browser. It works offline.

The goal was to answer a research question with defensible evidence, not to rank regions for the sake of it. Every finding is a **description of survey figures, not proof of cause**, and the project says so wherever it matters.

![Regional gaps in internet access narrowed sharply; gaps in employee use barely changed](Visualizations/Charts/20_headline_gap_change.png)

---

## 📄 Reports

| Report | What it covers |
|---|---|
| [Final Report](https://github.com/JLAnalystDev/Philippine-Business-Digital-Adoption/blob/main/Reports/Final_Report.md) | Findings, method, sensitivity checks and limitations |
| [Recommendations](https://github.com/JLAnalystDev/Philippine-Business-Digital-Adoption/blob/main/Reports/Recommendations.md) | Seven evidence-based recommendations |

---

## Table of contents

- [Live dashboard](#-live-dashboard)
- [Reports](#-reports)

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
13. [License](#license)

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
| Raw file | [`Data/Raw/3F4BSIC0.csv`](Data/Raw/3F4BSIC0.csv): 285 rows × 188 columns, semicolon-delimited, wide format (31 indicators × 6 years) |
| Geography | Philippines (national), 17 regions, and Negros Island Region (2015 only) |
| Industries | 15 labels in a hierarchy: Information economy, ICT sector, Content and media sector, and their sub-industries. *ICT-enabled services* appears in 2021 only |
| Cleaned file | [`Data/Processed/cleaned_dataset.csv.xlsx`](Data/Processed/cleaned_dataset.csv.xlsx): an Excel workbook whose first sheet holds the cleaned table, 1,710 rows × 45 columns, one row per region × industry × year |

**Two kinds of measure are used throughout:**

| Term | Meaning |
|---|---|
| Internet access (breadth) | Share of **establishments** with internet access |
| Employee use (depth) | Share of **employees** routinely using a computer with internet |

Computer ownership is also analysed. All 31 indicators are described in [`Data/Processed/data_dictionary.csv`](Data/Processed/data_dictionary.csv).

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
Philippine-Business-Digital-Adoption/
├── README.md
├── LICENSE
├── Requirements.txt
│
├── Data/
│   ├── Raw/
│   │   └── 3F4BSIC0.csv                     original PSA download, never edited
│   └── Processed/
│       ├── cleaned_dataset.csv.xlsx         cleaned dataset (Excel workbook, first sheet)
│       ├── data_dictionary.csv              meaning and unit of every column
│       ├── missing_value_report.csv         missing and suppressed values
│       ├── data_quality_flags.csv           records flagged during cleaning
│       └── phase1_cleaning_report.md        what was found and changed during cleaning
│
├── Notebook/
│   ├── Data_Exploration.ipynb               01: structure, coverage, distributions
│   ├── Jupyter Data_Cleaning.ipynb          02: the cleaning steps, checked against the cleaned data
│   ├── Exploratory_data_analysis.ipynb      03: regions, industries, trends, spread
│   └── Business_analysis.ipynb              04: KPIs, who lags, gap change, industry mix
│
├── SQL/
│   ├── 01_schema.sql                        table, adjustable thresholds and analysis views
│   ├── 02_data_quality_checks.sql           9 pass/fail checks on the data
│   ├── 03_analysis_queries.sql              9 business queries
│   └── run_sql.py                           builds the SQLite database and saves each result
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py                       load, validate and describe the dataset
│   └── analysis.py                          rankings, KPIs, trends, gaps and further analyses
│
├── Visualizations/
│   └── Charts/                              selected PNG charts and dashboard screenshots
│
├── Dashboard/
│   └── Dashboard .html                      interactive dashboard (open in a browser)
│
└── Reports/
    ├── Final_Report.md                      findings, method, sensitivity checks, limitations
    └── Recommendations.md                   seven evidence-based recommendations
```

## Methodology

1. **Inspect and clean.** The raw table was read as text, reshaped from wide to tidy form, and its hierarchical labels turned into explicit columns. `..` and `s` became blanks, never zeros. No record was deleted, imputed, capped or rounded, and every one of the 53,010 raw values was traced to the cleaned file. Details are in the [cleaning report](Data/Processed/phase1_cleaning_report.md) and the [data cleaning notebook](Notebook/Jupyter%20Data_Cleaning.ipynb).
2. **Explore.** Coverage, missing values, group sizes and distributions were examined before any conclusion was drawn ([data exploration](Notebook/Data_Exploration.ipynb), [exploratory analysis](Notebook/Exploratory_data_analysis.ipynb)).
3. **Analyse.** Regions are measured by their overall *information economy* total, industries by the national rows of the detailed industries. The analysis rules below are analyst choices, set as parameters in the [business analysis notebook](Notebook/Business_analysis.ipynb), [`SQL/01_schema.sql`](SQL/01_schema.sql) and [`src/analysis.py`](src/analysis.py):

   | Rule | Value |
   |---|---|
   | Gap | Group value minus the national information economy value in the same year (percentage points) |
   | Lags | At least 2 points below national on internet access, or at least 10 points below on employee use |
   | Ranked | Only groups with at least 10 establishments |
   | Values above 100% | Four Davao Region employee values (2019) are excluded from analysis only; the cleaned file keeps them, flagged |
   | 2015 | Values for Western Visayas, Central Visayas and Negros Island Region are marked as not comparable |

   Other methods used: industry-mix comparison (observed employee use against what a region's industries would predict) and a split of the national change into "within-industry" and "industry-mix" parts.
4. **Cross-check.** The same results were calculated three ways: in the notebook, in SQL and in `src/`. They agree (see [How to run](#how-to-run-the-project)).
5. **Report.** Findings, sensitivity to other thresholds, and limitations are in the [final report](Reports/Final_Report.md) and [recommendations](Reports/Recommendations.md).

## Dashboard preview

Open the [live dashboard](https://jlanalystdev.github.io/Philippine-Business-Digital-Adoption/Dashboard/Dashboard%20.html), or download the [dashboard file](https://github.com/JLAnalystDev/Philippine-Business-Digital-Adoption/blob/main/Dashboard/Dashboard%20.html) and open it in a browser. The downloaded file works offline. It has five tabs: Overview, Regions, Industries, Gaps, and Context & limits, with a choice of measure and year on the regional and industry views.

![Dashboard overview](Visualizations/Charts/preview_overview.png)

![Dashboard regions tab](Visualizations/Charts/preview_regions.png)

The numbers are built into the page. If the data or calculations change, the dashboard does not update by itself.

## Key findings

*Information economy only. Full detail, tables and charts are in [`Reports/Final_Report.md`](Reports/Final_Report.md). Suggested next steps are in [`Reports/Recommendations.md`](Reports/Recommendations.md).*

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

![Change in each region's gap, 2010 to 2021](Visualizations/Charts/16_regional_gap_change.png)

These are descriptive results. They show where gaps are, not why they exist.

## How to run the project

**Requirements:** Python 3.11 or newer. The libraries are listed in [`Requirements.txt`](Requirements.txt); `openpyxl` is also needed to read the cleaned Excel file.

All commands are run from the project folder.

### 1. Install the libraries

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r Requirements.txt openpyxl
pip install jupyterlab             # only needed to open the notebooks
```

### 2. Prepare the data (once)

The code reads CSV files from `data/processed/` and `data/raw/`. Save the script below as `prepare_data.py` in the project folder, then run `python prepare_data.py`. It creates those working copies and leaves the original files unchanged.

```python
from pathlib import Path
import shutil
import pandas as pd

Path("data/processed").mkdir(parents=True, exist_ok=True)
Path("data/raw").mkdir(parents=True, exist_ok=True)

pd.read_excel("Data/Processed/cleaned_dataset.csv.xlsx", sheet_name=0).to_csv(
    "data/processed/cleaned_dataset.csv", index=False)

if not Path("data/processed/data_dictionary.csv").exists():
    shutil.copy("Data/Processed/data_dictionary.csv", "data/processed/")

shutil.copy("Data/Raw/3F4BSIC0.csv", "data/raw/psa_dataset.csv")
```

### 3. Run the SQL checks and queries

```bash
python SQL/run_sql.py
```

This builds `data/processed/ict_adoption.db`, runs the 9 data checks and 9 business queries, and saves the results to `SQL/results/`.

### 4. Use the Python modules

```python
from src import data_loader, analysis

df = data_loader.load_dataset(validate=True)
print(analysis.kpi_summary(df, 2021).round(1))
print(analysis.lowest_regions(df, "internet", 2021, n=3).round(1))
```

### 5. Open the notebooks

```bash
jupyter lab Notebook/
```

Suggested order: `Data_Exploration`, `Jupyter Data_Cleaning`, `Exploratory_data_analysis`, `Business_analysis`. Use **Restart & Run All** to refresh the saved outputs. The last two also export charts to `visualizations/charts/`.

### 6. Open the dashboard

Double-click `Dashboard/Dashboard .html`. No setup is needed.

### What was tested

On a scratch copy on Linux (Python 3.13.18, pandas 3.0.5, openpyxl 3.1.5):

- The preparation script produced a table identical to the CSV used for the analysis (1,710 rows × 45 columns).
- The SQL step ran, passed its data checks and produced 13 result files.
- The `src/` example above ran.
- The code cells of `Exploratory_data_analysis` and `Business_analysis` ran without errors (executed outside Jupyter).

The `Data_Exploration` and `Jupyter Data_Cleaning` notebooks were not re-run in this test. Windows and macOS were not tested.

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

## License

The project is released under the [MIT License](LICENSE), © 2026 James Loyd P. Tapdasan. The PSA source data is not covered by this license.
