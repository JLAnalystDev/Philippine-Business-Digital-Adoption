-- Phase 6 | 01_schema.sql | SQLite
-- One row per region x industry x year (same layout as data/processed/cleaned_dataset.csv).
-- run_sql.py runs this file and then loads the CSV. Blank cells are loaded as NULL, never as 0.

DROP VIEW  IF EXISTS v_region;
DROP VIEW  IF EXISTS v_industry;
DROP VIEW  IF EXISTS v_region_industry;
DROP VIEW  IF EXISTS v_national;
DROP VIEW  IF EXISTS v_analysis;
DROP TABLE IF EXISTS ict;
DROP TABLE IF EXISTS params;

CREATE TABLE ict (
    source_line                           INTEGER,
    year                                  INTEGER,
    region                                TEXT,
    region_short                          TEXT,
    geo_level                             TEXT,
    is_national_total                     INTEGER,
    industry                              TEXT,
    industry_level                        INTEGER,
    industry_parent                       TEXT,
    is_leaf_industry                      INTEGER,
    data_status                           TEXT,
    number_of_establishments              INTEGER,
    pct_estab_computers_comm_equipment    REAL,
    pct_estab_internet_access             REAL,
    number_of_employees                   INTEGER,
    pct_emp_using_computer                REAL,
    pct_emp_using_computer_internet       REAL,
    pct_estab_web_presence                REAL,
    pct_estab_intranet                    REAL,
    pct_estab_extranet                    REAL,
    pct_estab_wired_lan                   REAL,
    pct_estab_wireless_lan                REAL,
    pct_estab_wan                         REAL,
    pct_estab_ecommerce_internet          REAL,
    pct_estab_mobile_transactions         REAL,
    pct_estab_use_internet_banking        REAL,
    pct_estab_use_finance_accounting      REAL,
    pct_estab_use_recruitment             REAL,
    pct_estab_use_staff_training          REAL,
    pct_estab_use_info_sharing_internal   REAL,
    pct_estab_use_info_sharing_external   REAL,
    pct_estab_use_email                   REAL,
    pct_estab_use_info_from_orgs          REAL,
    pct_estab_use_customer_service        REAL,
    pct_estab_use_online_delivery         REAL,
    pct_estab_use_voip_video              REAL,
    pct_estab_use_im_bulletin             REAL,
    pct_estab_use_gov_info                REAL,
    pct_estab_use_gov_forms_download      REAL,
    pct_estab_use_gov_forms_submit        REAL,
    pct_estab_use_gov_payments            REAL,
    pct_estab_social_media                REAL,
    dq_flags                              TEXT,
    geo_raw                               TEXT,
    industry_raw                          TEXT,
    PRIMARY KEY (year, region, industry)
);

-- Analyst choices from Phase 5. Edit here and run again.
CREATE TABLE params (min_base INTEGER, lag_breadth REAL, lag_depth REAL, coverage_min REAL);
INSERT INTO params VALUES (10, 2.0, 10.0, 85.0);

-- Analysis view: rows with values; the employee percentages above 100 are blanked here only.
CREATE VIEW v_analysis AS
SELECT year, region, region_short, geo_level, industry, is_leaf_industry,
       number_of_establishments AS establishments,
       number_of_employees      AS employees,
       pct_estab_computers_comm_equipment AS computers,
       pct_estab_internet_access          AS internet,
       CASE WHEN COALESCE(dq_flags,'') LIKE '%pct_over_100%' THEN NULL ELSE pct_emp_using_computer END          AS emp_computer,
       CASE WHEN COALESCE(dq_flags,'') LIKE '%pct_over_100%' THEN NULL ELSE pct_emp_using_computer_internet END AS emp_internet
FROM ict
WHERE data_status = 'value';

CREATE VIEW v_national AS
SELECT * FROM v_analysis WHERE region = 'Philippines' AND industry = 'Information economy';

-- 17 standard regions with their gap to the national figure (percentage points)
CREATE VIEW v_region AS
SELECT r.year, r.region_short AS name, r.establishments, r.employees, r.internet, r.emp_internet, r.computers,
       ROUND(r.internet     - n.internet,     1) AS gap_internet,
       ROUND(r.emp_internet - n.emp_internet, 1) AS gap_emp_internet,
       r.establishments >= p.min_base AS rankable,
       COALESCE(r.establishments >= p.min_base AND ROUND(r.internet     - n.internet,     1) <= -p.lag_breadth, 0) AS lag_breadth,
       COALESCE(r.establishments >= p.min_base AND ROUND(r.emp_internet - n.emp_internet, 1) <= -p.lag_depth,   0) AS lag_depth
FROM v_analysis r
JOIN v_national n ON n.year = r.year
CROSS JOIN params p
WHERE r.geo_level = 'region' AND r.industry = 'Information economy' AND r.region_short <> 'Negros Island Region';

-- The 10 detailed industries inside the Information economy, national rows
CREATE VIEW v_industry AS
SELECT i.year, i.industry AS name, i.establishments, i.employees, i.internet, i.emp_internet, i.computers,
       ROUND(i.internet     - n.internet,     1) AS gap_internet,
       ROUND(i.emp_internet - n.emp_internet, 1) AS gap_emp_internet,
       i.establishments >= p.min_base AS rankable,
       COALESCE(i.establishments >= p.min_base AND ROUND(i.internet     - n.internet,     1) <= -p.lag_breadth, 0) AS lag_breadth,
       COALESCE(i.establishments >= p.min_base AND ROUND(i.emp_internet - n.emp_internet, 1) <= -p.lag_depth,   0) AS lag_depth
FROM v_analysis i
JOIN v_national n ON n.year = i.year
CROSS JOIN params p
WHERE i.region = 'Philippines' AND i.is_leaf_industry = 1
  AND i.industry <> 'Information and Communication Technology-Enabled Services';

-- Region x detailed industry
CREATE VIEW v_region_industry AS
SELECT a.* FROM v_analysis a
WHERE a.geo_level = 'region' AND a.is_leaf_industry = 1 AND a.region_short <> 'Negros Island Region'
  AND a.industry <> 'Information and Communication Technology-Enabled Services';
