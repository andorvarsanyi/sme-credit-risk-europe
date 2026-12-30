-- Question: Which sectors were hit by higher energy prices and interest rates?
-- Loans started from July 2022 to December 2024 against loans started before July 2021 (their first year ended before the shock).
WITH l AS (
    SELECT sector, (coalesce(default_month, 999) <= 12)::INT AS d,
           CASE WHEN start_date < DATE '2021-07-01' THEN 'before' WHEN start_date BETWEEN DATE '2022-07-01' AND DATE '2024-12-31' THEN 'after' END AS period
    FROM core.fact_loan JOIN core.dim_sector USING (sector_id)
), g AS (
    SELECT sector, count(*) FILTER (period = 'before') AS n0, avg(d) FILTER (period = 'before') AS p0, count(*) FILTER (period = 'after') AS n1, avg(d) FILTER (period = 'after') AS p1
    FROM l GROUP BY 1
)
SELECT sector, n0 AS loans_before, n1 AS loans_after, round(100 * p0, 2) AS default_before_pct, round(100 * p1, 2) AS default_after_pct,
       round(100 * (p1 - p0), 2) AS change_points, round((p1 - p0) / sqrt(p0 * (1 - p0) / n0 + p1 * (1 - p1) / n1), 1) AS z_score
FROM g ORDER BY change_points DESC;
