-- Question: Is a payment that is 30 days late a useful warning?
WITH l AS (
    SELECT *, datediff('day', late_date, default_date) AS days_of_warning FROM core.fact_loan WHERE late_date <= DATE '2025-06-30' OR (late_date IS NULL AND default_date IS NOT NULL)
)
SELECT count(*) FILTER (late_date IS NOT NULL) AS loans_late, count(*) FILTER (late_date IS NOT NULL AND default_date IS NOT NULL) AS late_then_default,
       round(100 * avg((default_date IS NOT NULL)::INT) FILTER (late_date IS NOT NULL), 1) AS late_that_default_pct,
       round(100 * avg((late_date IS NOT NULL)::INT) FILTER (default_date IS NOT NULL), 1) AS defaults_with_warning_pct,
       round(median(days_of_warning)) AS median_days_of_warning
FROM l;
