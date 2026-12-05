-- Phase 6 | 03_analysis_queries.sql
-- Business questions from Phase 5, answered in SQL. "pp" = percentage points.

-- name: q1_national_kpis
-- How has national use changed between survey rounds?
SELECT year, computers, internet, emp_computer, emp_internet,
       ROUND(internet     - LAG(internet)     OVER (ORDER BY year), 1) AS internet_change_pp,
       ROUND(emp_internet - LAG(emp_internet) OVER (ORDER BY year), 1) AS emp_internet_change_pp
FROM v_national ORDER BY year;

-- name: q2_region_scorecard_2021
-- Which regions lag in the latest survey?
SELECT name AS region, establishments, internet, gap_internet, emp_internet, gap_emp_internet,
       CASE WHEN NOT rankable THEN 'not ranked'
            WHEN lag_breadth AND lag_depth THEN 'BOTH'
            WHEN lag_breadth THEN 'breadth only'
            WHEN lag_depth THEN 'depth only'
            ELSE 'neither' END AS lags_on
FROM v_region WHERE year = 2021 ORDER BY internet, emp_internet;

-- name: q3_industry_scorecard_2021
-- Which industries lag in the latest survey?
SELECT name AS industry, establishments, internet, gap_internet, emp_internet, gap_emp_internet,
       CASE WHEN NOT rankable THEN 'not ranked'
            WHEN lag_breadth AND lag_depth THEN 'BOTH'
            WHEN lag_breadth THEN 'breadth only'
            WHEN lag_depth THEN 'depth only'
            ELSE 'neither' END AS lags_on
FROM v_industry WHERE year = 2021 ORDER BY internet, emp_internet;

-- name: q4_persistence
-- In how many survey rounds has each group lagged?
SELECT 'region' AS group_type, name, SUM(rankable) AS rounds_ranked,
       SUM(lag_breadth) AS rounds_lag_breadth, SUM(lag_depth) AS rounds_lag_depth
FROM v_region GROUP BY name
UNION ALL
SELECT 'industry', name, SUM(rankable), SUM(lag_breadth), SUM(lag_depth)
FROM v_industry GROUP BY name
ORDER BY group_type DESC, rounds_lag_breadth DESC, rounds_lag_depth DESC, name;

-- name: q5_gap_change_2010_2021
-- Did each region's gap close?
WITH g AS (
    SELECT 'breadth' AS measure, name, year, rankable, gap_internet AS gap, (SELECT lag_breadth FROM params) AS th FROM v_region
    UNION ALL
    SELECT 'depth', name, year, rankable, gap_emp_internet, (SELECT lag_depth FROM params) FROM v_region
), e AS (
    SELECT measure, name, th,
           MAX(CASE WHEN year = 2010 THEN gap END) AS gap_2010,
           MAX(CASE WHEN year = 2021 THEN gap END) AS gap_2021,
           MIN(CASE WHEN year IN (2010, 2021) THEN rankable END) AS ok,
           AVG(CASE WHEN year IN (2010, 2013) AND rankable THEN gap END) AS early_avg,
           AVG(CASE WHEN year IN (2019, 2021) AND rankable THEN gap END) AS late_avg
    FROM g GROUP BY measure, name, th
)
SELECT measure, name AS region, gap_2010, gap_2021,
       ROUND(gap_2021 - gap_2010, 1) AS gap_change,
       ROUND(late_avg - early_avg, 1) AS gap_change_two_round_avg,
       CASE WHEN NOT ok OR gap_2010 IS NULL OR gap_2021 IS NULL THEN 'not classified'
            WHEN gap_2010 <= -th AND gap_2021 <= -th THEN 'still lagging'
            WHEN gap_2010 <= -th THEN 'caught up'
            WHEN gap_2021 <= -th THEN 'fell behind'
            ELSE 'not lagging at either end' END AS status
FROM e ORDER BY measure, gap_change;

-- name: q6_gap_summary_by_year
-- Are regions as a whole getting closer to the national figure?
SELECT year, COUNT(*) AS regions_ranked,
       ROUND(AVG(ABS(gap_internet)), 1)     AS avg_distance_internet,
       ROUND(AVG(ABS(gap_emp_internet)), 1) AS avg_distance_emp_internet,
       SUM(lag_breadth) AS regions_lag_breadth,
       SUM(lag_depth)   AS regions_lag_depth
FROM v_region WHERE rankable GROUP BY year ORDER BY year;

-- name: q7_industry_mix_test_2021
-- Is a region's employee use what its industry mix would predict?
WITH rates AS (
    SELECT n.name AS industry, n.emp_internet AS rate_national,
           MIN(MAX((n.employees * n.emp_internet - COALESCE(c.employees * c.emp_internet, 0))
                   / NULLIF(n.employees - COALESCE(c.employees, 0), 0), 0), 100) AS rate_outside_ncr
    FROM v_industry n
    LEFT JOIN v_region_industry c ON c.year = n.year AND c.industry = n.name AND c.region_short = 'NCR'
    WHERE n.year = 2021
), m AS (
    SELECT c.region_short AS region,
           SUM(c.employees) AS covered,
           SUM(c.employees * c.emp_internet)      / SUM(c.employees) AS observed,
           SUM(c.employees * r.rate_national)     / SUM(c.employees) AS expected,
           SUM(c.employees * r.rate_outside_ncr)  / SUM(c.employees) AS expected_ex_ncr
    FROM v_region_industry c JOIN rates r ON r.industry = c.industry
    WHERE c.year = 2021 AND c.employees IS NOT NULL AND c.emp_internet IS NOT NULL
    GROUP BY c.region_short
)
SELECT m.region,
       ROUND(100.0 * m.covered / t.employees, 1) AS coverage_pct,
       ROUND(m.observed, 1)                      AS observed,
       ROUND(m.expected, 1)                      AS expected_from_mix,
       ROUND(m.observed - m.expected, 1)         AS diff_vs_national_rates,
       ROUND(m.expected_ex_ncr, 1)               AS expected_ex_ncr,
       ROUND(m.observed - m.expected_ex_ncr, 1)  AS diff_vs_rates_outside_ncr,
       CASE WHEN 100.0 * m.covered / t.employees >= p.coverage_min THEN 'yes' ELSE 'no' END AS testable
FROM m
JOIN v_region t ON t.name = m.region AND t.year = 2021
CROSS JOIN params p
ORDER BY testable DESC, diff_vs_national_rates;

-- name: q8_national_change_split
-- How much of each national change is within industries, and how much is industry mix?
WITH periods(y0, y1) AS (VALUES (2010,2013), (2013,2015), (2015,2017), (2017,2019), (2019,2021), (2010,2021)),
pairs AS (
    SELECT y0, y1, a.name, a.employees AS e0, b.employees AS e1, a.emp_internet AS r0, b.emp_internet AS r1
    FROM periods
    JOIN v_industry a ON a.year = y0
    JOIN v_industry b ON b.year = y1 AND b.name = a.name
), s AS (
    SELECT y0, y1, r0, r1,
           1.0 * e0 / SUM(e0) OVER (PARTITION BY y0, y1) AS s0,
           1.0 * e1 / SUM(e1) OVER (PARTITION BY y0, y1) AS s1
    FROM pairs
), o AS (
    SELECT s.*, SUM(s0 * r0) OVER (PARTITION BY y0, y1) AS overall0 FROM s
)
SELECT y0 || '-' || y1 AS period,
       ROUND((SELECT emp_internet FROM v_national WHERE year = y1)
           - (SELECT emp_internet FROM v_national WHERE year = y0), 1) AS published_change,
       ROUND(SUM((r1 - r0) * (s0 + s1) / 2), 1)               AS within_industry,
       ROUND(SUM((s1 - s0) * ((r0 + r1) / 2 - overall0)), 1)  AS industry_mix
FROM o GROUP BY y0, y1 ORDER BY y1 - y0 > 4, y0;

-- name: q9_priority_cells_2021
-- Where are the remaining establishments without internet?
SELECT c.region_short AS region, c.industry, c.establishments, c.internet,
       ROUND(c.internet - n.internet, 1) AS gap_vs_same_industry,
       CAST(ROUND(c.establishments * (100 - c.internet) / 100) AS INTEGER) AS est_without_internet
FROM v_region_industry c
JOIN v_industry n ON n.year = c.year AND n.name = c.industry
CROSS JOIN params p
WHERE c.year = 2021 AND c.establishments >= p.min_base
  AND ROUND(c.internet - n.internet, 1) <= -p.lag_breadth
ORDER BY est_without_internet DESC, gap_vs_same_industry;
